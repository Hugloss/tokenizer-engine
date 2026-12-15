"""Experimental input-conditioned gate, matched additive control, and replayable Adam."""
from dataclasses import dataclass
import numpy as np
from features import _load_prior

_prior = _load_prior("model")
Network, softmax, nll = _prior.Network, _prior.softmax, _prior.nll


class InteractionNetwork(Network):
    def __init__(self,dims,classes,seed,*,interaction):
        if interaction not in ("gate","residual"):
            raise ValueError("unknown interaction")
        super().__init__(dims,classes,seed)
        self.interaction=interaction
        self.params["gateW"]=np.zeros((len(dims)*self.width,len(dims)))
        self.params["gateb"]=np.zeros(len(dims))

    def forward(self,x,mask):
        if not any(mask) or len(mask)!=len(self.dims):
            raise ValueError("invalid branch mask")
        x=self._masked(x,mask)
        p=self.params
        enable=np.asarray(mask,dtype=bool)
        pre=[a@p[f"v{i}W"]+p[f"v{i}b"] for i,a in enumerate(x)]
        h=np.stack([np.maximum(v,0)*on for v,on in zip(pre,enable)],axis=1)
        flat=h.reshape(len(h),-1)
        scores=flat@p["gateW"]+p["gateb"]
        if self.interaction=="gate":
            alpha=np.zeros_like(scores)
            alpha[:,enable]=softmax(scores[:,enable])
            scale=alpha*enable.sum()
            merged=(h*scale[:,:,None]).reshape(len(h),-1)
        else:
            alpha=None
            merged=(h+(scores*enable)[:,:,None]).reshape(len(h),-1)
        f=merged@p["fusionW"]+p["fusionb"]
        hidden=np.maximum(f,0)
        probs=softmax(hidden@p["outW"]+p["outb"])
        return probs,(x,pre,h,flat,alpha,merged,f,hidden,enable)

    def loss_grad(self,x,y,mask,l2=.0001):
        probs,cache=self.forward(x,mask)
        inputs,pre,h,flat,alpha,merged,f,hidden,enable=cache
        p=self.params
        loss=nll(probs,y)+.5*l2*sum(float(np.sum(v*v)) for k,v in p.items() if k.endswith("W"))
        d=probs.copy();d[np.arange(len(y)),y]-=1;d/=len(y)
        grad={}
        def back(name,values,delta):
            grad[name+"W"]=values.T@delta+l2*p[name+"W"]
            grad[name+"b"]=delta.sum(axis=0)
            return delta@p[name+"W"].T
        df=back("out",hidden,d)*(f>0)
        du=back("fusion",merged,df).reshape(h.shape)
        if self.interaction=="gate":
            da=(du*h).sum(axis=2)
            ds=enable.sum()*alpha*(da-(alpha*da).sum(axis=1,keepdims=True))
            dh=du*(enable.sum()*alpha[:,:,None])
        else:
            ds=du.sum(axis=2)*enable
            dh=du*enable[None,:,None]
        dh+=back("gate",flat,ds).reshape(h.shape)
        for i,(a,z) in enumerate(zip(inputs,pre)):
            back(f"v{i}",a,dh[:,i,:]*(z>0)*enable[i])
        return loss,grad

    def weights(self,x,mask):
        if self.interaction!="gate":
            return None
        return self.forward(x,mask)[1][4]

    def parameter_count(self,mask):
        total,base_active=super().parameter_count(mask)
        active=sum(mask)
        additional=self.params["gateW"].size+self.params["gateb"].size
        return total,base_active-additional+active*self.width*active+active


@dataclass(frozen=True)
class FitResult:
    probabilities: np.ndarray
    weights: np.ndarray | None
    best_epoch: int
    dev_loss: float
    train_loss: float
    stored_parameters: int
    active_parameters: int


def fit(train_x,train_y,dev_x,dev_y,test_x,seed,mask,kind,*,epochs=120,lr=.02,l2=.0001):
    dims=tuple(a.shape[1] for a in train_x)
    net=(InteractionNetwork(dims,2,seed,interaction=kind) if kind in ("gate","residual")
         else Network(dims,2,seed,linear=(kind=="linear")))
    p=net.params
    m={k:np.zeros_like(v) for k,v in p.items()}
    v={k:np.zeros_like(a) for k,a in p.items()}
    best=float("inf"); best_p=None; best_epoch=0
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
    weights=net.weights(test_x,mask) if kind=="gate" else None
    return FitResult(net.probabilities(test_x,mask),weights,best_epoch,best,
                     nll(net.probabilities(train_x,mask),train_y),total,active)
