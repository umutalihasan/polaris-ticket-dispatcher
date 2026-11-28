"""Синтетические CPU/CUDA контракты; не читает данные, не обучает модели."""
import math
import time
import unittest
import torch
import torch.nn.functional as F
from safetensors.torch import save as tensor_save, load as tensor_load
from src.ml.research_r66_d01_loss import *
_START=time.monotonic()
_CAP=None

class _EncoderSpy:
    def __init__(self,bank,parameter):
        self.bank=bank; self.parameter=parameter
    def __call__(self,**inputs):
        from types import SimpleNamespace
        values=self.bank[inputs['input_ids'][:,1]]@self.parameter
        return SimpleNamespace(last_hidden_state=values[:,None,:].expand(-1,inputs['input_ids'].shape[1],-1))

class _ModelSpy:
    def __init__(self):
        from types import SimpleNamespace
        self.e=sample((6,5),967501,dtype=torch.float32).cuda().requires_grad_(True)
        self.h=sample((5,10),967502,dtype=torch.float32).cuda().requires_grad_(True)
        bank=sample((64,6),967503,dtype=torch.float32).cuda()
        self.enc=SimpleNamespace(model=_EncoderSpy(bank,self.e),spec={'pooling':'cls'},special=(101,102,0))
        self.params=[self.e,self.h]
    def forward(self,sequences):
        packed=bert_batch(sequences,self.enc.special,MAX_LENGTH)
        inputs={k:torch.from_numpy(v).cuda() for k,v in packed.items()}
        with torch.autocast('cuda',dtype=torch.bfloat16):
            return (self.enc.model(**inputs).last_hidden_state[:,0,:].float()@self.h).float()
    def guard(self):
        require(all(torch.isfinite(p).all().item() for p in self.params),'Nonfinite synthetic parameter')

class _OptimizerSpy:
    # No torch optimizer and no parameter update: records control-flow only.
    def __init__(self,parameters): self.parameters=parameters; self.zeros=0; self.steps=0
    def zero_grad(self,set_to_none):
        self.zeros+=1
        for p in self.parameters: p.grad=None
    def step(self): self.steps+=1

class UpdateAdapterContracts(unittest.TestCase):
    def setUp(self): health()
    def tearDown(self): health()
    def test_real_adapter_gradient_scaling_with_no_update_spy(self):
        for n in (32,27,6,3):
            for active in (False,True):
                with self.subTest(rows=n,active=active):
                    m=_ModelSpy(); opt=_OptimizerSpy(m.params)
                    original=[p.detach().clone() for p in m.params]
                    sequences=[[101,j,102] for j in range(n)]
                    y=torch.arange(n,dtype=torch.int64).cuda()%10
                    weights=torch.linspace(.2,2.7,n,device='cuda')
                    ay,ag=labels_and_groups('cuda'); aux_seq=[[101,40+j,102] for j in range(8)]
                    auxiliary=(aux_seq,ay,ag) if active else None
                    result=d01_optimizer_update(m,opt,sequences,y,weights,16 if active else 15,auxiliary)
                    reference=0.
                    for start in range(0,n,8):
                        end=min(n,start+8)
                        reference=reference+(F.cross_entropy(m.forward(sequences[start:end]),y[start:end],reduction='none')*weights[start:end]).sum()/n
                    if active:
                        packed=bert_batch(aux_seq,m.enc.special,MAX_LENGTH)
                        inputs={k:torch.from_numpy(v).cuda() for k,v in packed.items()}
                        with torch.autocast('cuda',dtype=torch.bfloat16):
                            z=m.enc.model(**inputs).last_hidden_state[:,0,:]
                        reference=reference+AUX_WEIGHT*supcon_loss(z,ay,ag)
                    expected=torch.autograd.grad(reference,m.params)
                    norm=torch.linalg.vector_norm(torch.stack([g.norm() for g in expected]))
                    factor=torch.clamp(1./(norm+1e-6),max=1.)
                    for p,g in zip(m.params,expected):
                        self.assertTrue(torch.allclose(p.grad,g*factor,atol=2e-4,rtol=2e-3))
                    self.assertEqual((opt.zeros,opt.steps),(1,1))
                    self.assertEqual(result['CE_rows'],n)
                    self.assertEqual(result['aux_rows'],8 if active else 0)
                    self.assertTrue(all(torch.equal(p.detach(),before) for p,before in zip(m.params,original)))
    def test_aux_schedule_mismatch_rejected_before_optimizer(self):
        for step,aux in ((16,None),(15,([],[],[]))):
            with self.assertRaises(ValueError):
                d01_optimizer_update(None,None,[[101,0,102]],[0],[1.],step,aux)
    def test_adapter_main_batch_mismatch_rejected(self):
        with self.assertRaises(ValueError):
            d01_optimizer_update(None,None,[[101,0,102]],[0,1],[1.],15,None)

def health():
    global _CAP
    if _CAP is None:
        from src.ml.research_r66_d01_io import audit_guard, configuration
        from src.ml.research_r66_d01_gpu import environment
        audit_guard([],allow_train=False)
        environment(configuration())
        free,total=torch.cuda.mem_get_info()
        _CAP=min(5*1024**3,free-512*1024**2)
        require(_CAP>0,'Insufficient GPU reserve')
        torch.cuda.set_per_process_memory_fraction(_CAP/total)
    require(time.monotonic()-_START<180,'Synthetic test timeout')
    torch.cuda.synchronize()
    free,_=torch.cuda.mem_get_info()
    require(free>=512*1024**2 and torch.cuda.memory_reserved()<=_CAP,'GPU reserve/cap')

def sample(shape, seed=967201, dtype=torch.float64):
    generator = torch.Generator(device="cpu")
    generator.manual_seed(seed)
    return torch.randn(
        shape, generator=generator, dtype=torch.float64
    ).to(dtype)

def labels_and_groups(device="cpu"):
    return (
        torch.tensor([0, 0, 1, 1, 2, 2, 3, 3], device=device),
        torch.arange(8, device=device, dtype=torch.int64)
    )

def scalar_reference(embeddings, labels, groups):
    rows = embeddings.detach().double().cpu().tolist()
    yy, gg = labels.cpu().tolist(), groups.cpu().tolist()
    rows = [
        [value / math.sqrt(math.fsum(v * v for v in row)) for value in row]
        for row in rows
    ]
    losses = []
    for i in range(8):
        logits = {
            j: math.fsum(a * b for a, b in zip(rows[i], rows[j])) / TEMPERATURE
            for j in range(8) if j != i and gg[j] != gg[i]
        }
        positives = [value for j, value in logits.items() if yy[j] == yy[i]]
        maximum = max(logits.values())
        log_denominator = maximum + math.log(math.fsum(
            math.exp(value - maximum) for value in logits.values()
        ))
        losses.append(log_denominator - math.fsum(positives) / len(positives))
    return math.fsum(losses) / 8

class LossContracts(unittest.TestCase):
    def setUp(self):
        health()

    def tearDown(self):
        health()

    def test_uniform_vectors_equal_log7(self):
        y, g = labels_and_groups()
        loss = supcon_loss(torch.ones(8, 5, dtype=torch.float64), y, g)
        self.assertAlmostEqual(float(loss), math.log(7), places=12)

    def test_separated_classes_lower_loss(self):
        y, g = labels_and_groups()
        separated = torch.eye(4, dtype=torch.float64).repeat_interleave(2, dim=0)
        loss = supcon_loss(separated, y, g)
        self.assertGreaterEqual(float(loss), 0.)
        self.assertLess(float(loss), .001)

    def test_scalar_reference_and_group_mask(self):
        x = sample((8, 6))
        y, g = labels_and_groups()
        g = torch.tensor([0, 1, 0, 2, 3, 4, 5, 6])
        self.assertAlmostEqual(
            float(supcon_loss(x, y, g)),
            scalar_reference(x, y, g),
            places=11
        )

    def test_permutation_invariance(self):
        x = sample((8, 6))
        y, g = labels_and_groups()
        order = torch.tensor([7, 2, 0, 5, 1, 6, 3, 4])
        self.assertTrue(torch.allclose(
            supcon_loss(x, y, g),
            supcon_loss(x[order], y[order], g[order]),
            rtol=1e-12, atol=1e-12
        ))

    def test_invalid_positive_and_negative_sets_rejected(self):
        x = sample((8, 6))
        y, g = labels_and_groups()
        for bad_y, bad_g in (
            (torch.arange(8), g),
            (torch.zeros(8, dtype=torch.int64), g),
            (y, torch.zeros(8, dtype=torch.int64))
        ):
            with self.subTest(labels=bad_y.tolist(), groups=bad_g.tolist()):
                with self.assertRaises(ValueError):
                    supcon_loss(x, bad_y, bad_g)

    def test_nonfinite_zero_and_temperature_rejected(self):
        y, g = labels_and_groups()
        for value in (0., float("nan"), float("inf")):
            x = sample((8, 6))
            x[0] = value
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    supcon_loss(x, y, g)
        with self.assertRaises(ValueError):
            supcon_loss(sample((8, 6)), y, g, temperature=0.)

    def test_double_autograd_gradcheck(self):
        x = sample((8, 5)).requires_grad_(True)
        y, g = labels_and_groups()
        self.assertTrue(torch.autograd.gradcheck(
            lambda value: supcon_loss(value, y, g),
            (x,), eps=1e-6, atol=1e-5, rtol=1e-3, fast_mode=False
        ))

    def test_all_rows_receive_gradient_and_rng_is_unchanged(self):
        x = sample((8, 6)).requires_grad_(True)
        y, g = labels_and_groups()
        rng = torch.get_rng_state().clone()
        loss = supcon_loss(x, y, g)
        gradient, = torch.autograd.grad(loss, x)
        self.assertTrue(loss.requires_grad)
        self.assertTrue(torch.isfinite(gradient).all())
        self.assertTrue((gradient.norm(dim=1) > 0).all())
        self.assertTrue(torch.equal(rng, torch.get_rng_state()))

    def test_ce_actual_rows_and_no_weight_sum_normalization(self):
        logits = sample((3, 10))
        y = torch.tensor([0, 3, 7])
        weights = torch.tensor([.2, 1.7, 3.4], dtype=torch.float64)
        expected = (
            F.cross_entropy(logits, y, reduction="none") * weights
        ).sum() / 3
        measured = ce_ic_micro(logits, y, weights, 3)
        self.assertTrue(torch.allclose(measured, expected, atol=1e-12, rtol=1e-12))
        self.assertTrue(torch.allclose(
            ce_ic_micro(logits, y, weights * 2, 3),
            measured * 2, atol=1e-12, rtol=1e-12
        ))

    def test_importance_correction_expected_objective(self):
        logits = sample((4, 10))
        y = torch.tensor([0, 1, 2, 3])
        q = torch.tensor([.1, .2, .3, .4], dtype=torch.float64)
        native_weights = torch.tensor([2., .8, 1.2, .2], dtype=torch.float64)
        losses = F.cross_entropy(logits, y, reduction="none")
        corrected = native_weights / (4 * q)
        self.assertTrue(torch.allclose(
            (q * corrected * losses).sum(),
            (native_weights * losses).sum() / 4,
            atol=1e-12, rtol=1e-12
        ))

    def test_accumulated_gradients_full_and_partial_batches(self):
        aux_y, aux_g = labels_and_groups()

        for n in (32, 27, 6, 3):
            for active in (False, True):
                with self.subTest(rows=n, auxiliary_active=active):
                    x = sample((n, 6), seed=967210 + n)
                    aux_x = sample((8, 6), seed=967250 + n)
                    y = torch.arange(n, dtype=torch.int64) % 10
                    weights = torch.linspace(.2, 2.7, n, dtype=torch.float64)

                    encoder = sample((6, 5), seed=967300).requires_grad_(True)
                    head = sample((5, 10), seed=967301).requires_grad_(True)
                    logits = (x @ encoder) @ head
                    whole = (
                        F.cross_entropy(logits, y, reduction="none") * weights
                    ).sum() / n
                    if active:
                        whole = whole + AUX_WEIGHT * supcon_loss(
                            aux_x @ encoder, aux_y, aux_g
                        )
                    expected = torch.autograd.grad(whole, (encoder, head))

                    e2 = encoder.detach().clone().requires_grad_(True)
                    h2 = head.detach().clone().requires_grad_(True)
                    original_e = e2.detach().clone()
                    original_h = h2.detach().clone()

                    for start in range(0, n, 8):
                        stop = min(start + 8, n)
                        micro_logits = (x[start:stop] @ e2) @ h2
                        ce_ic_micro(
                            micro_logits, y[start:stop], weights[start:stop], n
                        ).backward()

                    if active:
                        (AUX_WEIGHT * supcon_loss(
                            aux_x @ e2, aux_y, aux_g
                        )).backward()

                    self.assertTrue(torch.allclose(
                        e2.grad, expected[0], atol=1e-10, rtol=1e-10
                    ))
                    self.assertTrue(torch.allclose(
                        h2.grad, expected[1], atol=1e-10, rtol=1e-10
                    ))
                    self.assertTrue(torch.equal(e2.detach(), original_e))
                    self.assertTrue(torch.equal(h2.detach(), original_h))

    def test_cpu_outer_bf16_keeps_loss_fp32(self):
        x = sample((8, 16), dtype=torch.float32).to(
            torch.bfloat16
        ).requires_grad_(True)
        y, g = labels_and_groups()
        with torch.autocast("cpu", dtype=torch.bfloat16):
            loss = supcon_loss(x, y, g)
        gradient, = torch.autograd.grad(loss, x)
        self.assertEqual(loss.dtype, torch.float32)
        self.assertTrue(torch.isfinite(gradient).all())

    def test_cuda_loss_and_gradient_match_cpu(self):
        x = sample((8, 16), dtype=torch.float32).requires_grad_(True)
        y, g = labels_and_groups()
        cpu_loss = supcon_loss(x, y, g)
        cpu_gradient, = torch.autograd.grad(cpu_loss, x)

        cuda_x = x.detach().cuda().requires_grad_(True)
        cuda_y, cuda_g = y.cuda(), g.cuda()
        rng = torch.cuda.get_rng_state().clone()
        cuda_loss = supcon_loss(cuda_x, cuda_y, cuda_g)
        cuda_gradient, = torch.autograd.grad(cuda_loss, cuda_x)

        self.assertTrue(torch.allclose(
            cuda_loss.cpu(), cpu_loss.detach(), atol=1e-5, rtol=1e-4
        ))
        self.assertTrue(torch.allclose(
            cuda_gradient.cpu(), cpu_gradient, atol=1e-5, rtol=1e-4
        ))
        self.assertTrue(torch.equal(rng, torch.cuda.get_rng_state()))

    def test_cuda_outer_bf16_keeps_loss_fp32(self):
        x = sample((8, 384), dtype=torch.float32).to(
            device="cuda", dtype=torch.bfloat16
        ).requires_grad_(True)
        y, g = labels_and_groups("cuda")
        with torch.autocast("cuda", dtype=torch.bfloat16):
            loss = supcon_loss(x, y, g)
        gradient, = torch.autograd.grad(loss, x)
        self.assertEqual(loss.dtype, torch.float32)
        self.assertTrue(torch.isfinite(gradient).all())
        self.assertTrue((gradient.float().norm(dim=1) > 0).all())

    def test_epoch_auxiliary_cursor_all_folds(self):
        for rows in (18086, 18139, 18179):
            per_epoch = math.ceil(rows / 32)
            for epoch in (1, 2, 3):
                steps = epoch * per_epoch
                cursor = epoch_cursor(epoch, rows, steps, steps // 16)
                self.assertEqual(
                    cursor["completed_aux_batches"],
                    sum(auxiliary_due(step) for step in range(1, steps + 1))
                )
            final = epoch_cursor(3, rows, 3 * per_epoch, 106)
            self.assertEqual(final["next_aux_array_index"], 106)
            self.assertIsNone(final["next_aux_global_step"])

    def test_wrong_epoch_cursor_rejected(self):
        for values in (
            (2, 18086, 1132, 35, 0, False),
            (2, 18086, 1131, 70, 0, False),
            (2, 18086, 1132, 70, 1, False),
            (2, 18086, 1132, 70, 0, True)
        ):
            with self.subTest(values=values):
                with self.assertRaises(ValueError):
                    epoch_cursor(*values)

    def test_synthetic_memory_serialization_roundtrip(self):
        tensors = {
            "synthetic.parameter": sample((3, 4)).contiguous(),
            "synthetic.moment": sample((3, 4), seed=967401).contiguous(),
            "rng.cpu": torch.get_rng_state().clone().contiguous()
        }
        encoded = tensor_save(tensors)
        restored = tensor_load(encoded)
        self.assertEqual(set(restored), set(tensors))
        for name in tensors:
            self.assertEqual(restored[name].dtype, tensors[name].dtype)
            self.assertTrue(torch.equal(restored[name], tensors[name]))
