"""Jointly optimized symmetric shared embedding banks, with exact masked controls."""
from dataclasses import dataclass
import numpy as np
from features import prior

_prior_model=prior._load_prior("model")
Network,softmax,nll=_prior_model.Network,_prior_model.softmax,_prior_model.nll


class Siamese:
    def __init__(self,scalar_dim,dims,seed,*,width=8,hidden=24):
        self.scalar_dim=scalar_dim;self.dims=tuple(dims);self.width=width;self.hidden=hidden
        rng=np.random.default_rng(seed);self.params={}
        for i,d in enumerate(dims):
            self.params[f"bank{i}W"]=rng.normal(0,np.sqrt(1/d),(d,width))
            self.params[f"bank{i}b"]=np.zeros(width)
        self.params["hiddenW"]=rng.normal(0,np.sqrt(2/(scalar_dim+2*width*len(dims))),
                                          (scalar_dim+2*width*len(dims),hidden))
        self.params["hiddenb"]=np.zeros(hidden)
        self.params["outW"]=rng.normal(0,np.sqrt(1/hidden),(hidden,2))
        self.params["outb"]=np.zeros(2)

    def forward(self,x,mask):
        s,banks=x;p=self.params
        if len(mask)!=len(banks) or len(banks)!=len(self.dims):
            raise ValueError("invalid mask")
        features=[s];cache=[]
        for i,((a,b),enabled) in enumerate(zip(banks,mask)):
            u=np.tanh(a@p[f"bank{i}W"]+p[f"bank{i}b"])
            v=np.tanh(b@p[f"bank{i}W"]+p[f"bank{i}b"])
            features.extend((np.abs(u-v)*enabled,(u*v)*enabled))
            cache.append((a,b,u,v,enabled))
        merged=np.concatenate(features,axis=1)
        pre=merged@p["hiddenW"]+p["hiddenb"];h=np.maximum(pre,0)
        probs=softmax(h@p["outW"]+p["outb"])
        return probs,(cache,merged,pre,h)

    def probabilities(self,x,mask):
        return self.forward(x,mask)[0]

    def loss_grad(self,x,y,mask,l2=.0001):
        probs,(cache,merged,pre,h)=self.forward(x,mask);p=self.params
        loss=nll(probs,y)+.5*l2*sum(float(np.sum(v*v)) for k,v in p.items() if k.endswith("W"))
        d=probs.copy();d[np.arange(len(y)),y]-=1;d/=len(y)
        grad={}
        def back(name,values,delta):
            grad[name+"W"]=values.T@delta+l2*p[name+"W"]
            grad[name+"b"]=delta.sum(axis=0)
            return delta@p[name+"W"].T
        df=back("out",h,d)*(pre>0)
        dm=back("hidden",merged,df)
        for i,(a,b,u,v,enabled) in enumerate(cache):
            start=self.scalar_dim+i*2*self.width
            dd=dm[:,start:start+self.width]*enabled
            dp=dm[:,start+self.width:start+2*self.width]*enabled
            sign=np.sign(u-v)
            du=(dd*sign+dp*v)*(1-u*u)
            dv=(-dd*sign+dp*u)*(1-v*v)
            grad[f"bank{i}W"]=a.T@du+b.T@dv+l2*p[f"bank{i}W"]
            grad[f"bank{i}b"]=(du+dv).sum(axis=0)
        return loss,grad

    def parameter_count(self,mask):
        total=sum(v.size for v in self.params.values())
        inactive=sum((d+1)*self.width+2*self.width*self.hidden for d,on in zip(self.dims,mask) if not on)
        return total,total-inactive


class ScalarWide:
    """Scalar-only dense control with width fixed by rich parameter budget."""
    def __init__(self,scalar_dim,hidden,seed):
        rng=np.random.default_rng(seed)
        self.params={"hiddenW":rng.normal(0,np.sqrt(2/scalar_dim),(scalar_dim,hidden)),
                     "hiddenb":np.zeros(hidden),"outW":rng.normal(0,np.sqrt(1/hidden),(hidden,2)),
                     "outb":np.zeros(2)}

    def probabilities(self,x,mask):
        return self.forward(x)[0]

    def forward(self,x):
        s=x[0];p=self.params
        pre=s@p["hiddenW"]+p["hiddenb"];h=np.maximum(pre,0)
        return softmax(h@p["outW"]+p["outb"]),(s,pre,h)

    def loss_grad(self,x,y,mask,l2=.0001):
        probs,(s,pre,h)=self.forward(x);p=self.params
        loss=nll(probs,y)+.5*l2*sum(float(np.sum(v*v)) for k,v in p.items() if k.endswith("W"))
        d=probs.copy();d[np.arange(len(y)),y]-=1;d/=len(y)
        dh=(d@p["outW"].T)*(pre>0)
        grad={"outW":h.T@d+l2*p["outW"],"outb":d.sum(axis=0),
              "hiddenW":s.T@dh+l2*p["hiddenW"],"hiddenb":dh.sum(axis=0)}
        return loss,grad

    def parameter_count(self,mask):
        n=sum(v.size for v in self.params.values());return n,n


@dataclass(frozen=True)
class FitResult:
    probabilities: tuple[np.ndarray,...]
    best_epoch: int
    dev_loss: float
    train_loss: float
    stored_parameters: int
    active_parameters: int


def fit(train_x,train_y,dev_x,dev_y,eval_x,seed,mask,kind,*,epochs=120,lr=.02,l2=.0001):
    # Prior fixed/linear controls use exact EXP056 Network architecture on
    # EXP057's scalar views. Others use the richer pair input.
    if kind in ("prior_fixed","prior_linear"):
        net=Network(tuple(a.shape[1] for a in train_x),2,seed,linear=(kind=="prior_linear"))
    else:
        s,banks=train_x;dims=tuple(a.shape[1] for a,b in banks)
        net=Siamese(s.shape[1],dims,seed)
        if kind=="scalar_wide":
            rich=net.parameter_count((True,)*len(dims))[0]
            net=ScalarWide(s.shape[1],(rich-2)//(s.shape[1]+3),seed)
        elif kind not in ("embedding","scalar"):
            raise ValueError("unknown model")
    p=net.params;m={k:np.zeros_like(v) for k,v in p.items()};v={k:np.zeros_like(a) for k,a in p.items()}
    best=float("inf");best_p=None;best_epoch=0
    for step in range(1,epochs+1):
        loss,grad=net.loss_grad(train_x,train_y,mask,l2)
        if not np.isfinite(loss) or any(not np.isfinite(g).all() for g in grad.values()):
            raise ValueError("nonfinite training")
        for k in p:
            m[k]=.9*m[k]+.1*grad[k];v[k]=.999*v[k]+.001*grad[k]*grad[k]
            p[k]-=lr*(m[k]/(1-.9**step))/(np.sqrt(v[k]/(1-.999**step))+1e-8)
        dev=nll(net.probabilities(dev_x,mask),dev_y)
        if dev<best:
            best=dev;best_epoch=step;best_p={k:a.copy() for k,a in p.items()}
    if best_p is None:
        raise ValueError("no finite development checkpoint")
    net.params=best_p
    total,active=net.parameter_count(mask)
    return FitResult(tuple(net.probabilities(a,mask) for a in eval_x),
                     best_epoch,best,nll(net.probabilities(train_x,mask),train_y),total,active)
