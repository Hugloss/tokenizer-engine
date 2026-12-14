"""Post-hoc EXP014 amendment: path-only metadata must not change canonical model identity."""
from copy import deepcopy
import unittest
from sentencepiece import sentencepiece_model_pb2 as pb2
from benchmark import model_identity

class ModelIdentityTests(unittest.TestCase):
    def test_only_path_metadata_is_discarded(self):
        a=pb2.ModelProto()
        a.trainer_spec.input.append('/tmp/first/train.txt')
        a.trainer_spec.model_prefix='/tmp/first/model'
        a.pieces.add(piece='a',score=-1.0)
        b=deepcopy(a)
        b.trainer_spec.input[0]='/tmp/second/train.txt'
        b.trainer_spec.model_prefix='/tmp/second/model'
        left=model_identity(a.SerializeToString(deterministic=True))
        right=model_identity(b.SerializeToString(deterministic=True))
        self.assertNotEqual(left['model_sha256'],right['model_sha256'])
        self.assertEqual(left['path_neutral_sha256'],right['path_neutral_sha256'])

    def test_piece_changes_remain_detectable(self):
        a=pb2.ModelProto()
        a.pieces.add(piece='a',score=-1.0)
        b=deepcopy(a)
        b.pieces[0].piece='b'
        self.assertNotEqual(model_identity(a.SerializeToString())['path_neutral_sha256'],
                            model_identity(b.SerializeToString())['path_neutral_sha256'])

if __name__=='__main__':unittest.main()
