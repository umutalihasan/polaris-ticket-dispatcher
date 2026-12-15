"""Offline CPU S02/J02 encoder for the saved Endava benchmark C models."""

from contextlib import redirect_stdout, suppress
import hashlib
import json
import os
import platform
from pathlib import Path
from queue import Empty, Queue
import subprocess
import sys
from importlib.metadata import version
from threading import Thread


ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT = ROOT / 'runs/p097r3-models/S02'
SNAPSHOT_SHA = 'c9f27efcb6e213ff89ec93e19f31ccee8e02e136718603037f2a87d58e9d90af'
PACKAGES = {'torch': '2.14.0+cu130', 'numpy': '2.5.5', 'transformers': '5.24.1',
            'safetensors': '0.8.0', 'huggingface-hub': '2.5.0'}
OFFLINE = {'HF_HUB_OFFLINE': '1', 'TRANSFORMERS_OFFLINE': '1', 'HF_HUB_DISABLE_TELEMETRY': '1',
           'HF_HUB_DISABLE_IMPLICIT_TOKEN': '1', 'TOKENIZERS_PARALLELISM': 'false',
           'OMP_NUM_THREADS': '1', 'MKL_NUM_THREADS': '1', 'OPENBLAS_NUM_THREADS': '1'}
TOKEN_LIMIT = 512
FIELD_DIMENSIONS = 384


def verify_snapshot():
    def verify_file(path, digest, maximum):
        relative = path.relative_to(ROOT)
        for part in (relative, *relative.parents):
            entry = ROOT / part
            stat = entry.lstat()
            if entry.is_symlink() or getattr(stat, 'st_file_attributes', 0) & 0x400:
                raise ValueError('Linked S02 snapshot path')
        if not path.is_file() or path.stat().st_size > maximum:
            raise ValueError('Invalid S02 snapshot member: ' + path.name)
        with path.open('rb') as stream:
            if hashlib.file_digest(stream, 'sha256').hexdigest() != digest:
                raise ValueError('S02 fingerprint mismatch: ' + path.name)

    manifest = SNAPSHOT / 'snapshot.json'
    verify_file(manifest, SNAPSHOT_SHA, 64 * 1024)
    pins = json.loads(manifest.read_bytes())['files']
    for name, digest in pins.items():
        verify_file(SNAPSHOT / name, digest, 160 * 1024**2)
    if {path.relative_to(SNAPSHOT).as_posix() for path in SNAPSHOT.rglob('*') if path.is_file()} != {
        'snapshot.json', *pins
    }:
        raise ValueError('Unexpected files in S02 snapshot')


def chunk_ranges(length, maximum):
    """The R3 S02 recipe uses the subject head and up to four body chunks."""
    capacity = TOKEN_LIMIT - 2
    count = (length + capacity - 1) // capacity
    indices = range(count) if count <= maximum else ([0] if maximum == 1 else [0, 1, count - 2, count - 1])
    return [(i * capacity, min(length, (i + 1) * capacity)) for i in indices]


def load_encoder(*, linux_probe=False):
    expected = {**PACKAGES, 'torch': '2.14.0+cpu'} if linux_probe else PACKAGES
    if ((linux_probe and (platform.system(), platform.machine()) != ('Linux', 'x86_64'))
            or sys.version_info[:2] != (3, 13) or {name: version(name) for name in expected} != expected):
        raise ValueError('Endava S02 requires the pinned semantic Python and packages')
    verify_snapshot()
    import numpy as np
    import torch
    from transformers import AutoModel, AutoTokenizer

    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    torch.set_float32_matmul_precision('highest')
    tokenizer = AutoTokenizer.from_pretrained(str(SNAPSHOT), local_files_only=True, trust_remote_code=False)
    model, loading = AutoModel.from_pretrained(str(SNAPSHOT), local_files_only=True, trust_remote_code=False,
        use_safetensors=True, dtype=torch.float32, add_pooling_layer=False, output_loading_info=True)
    if any(loading.get(name) for name in ('missing_keys', 'mismatched_keys', 'error_msgs')):
        raise ValueError('Endava S02 model loading mismatch')
    if model.config.model_type != 'bert' or model.config.hidden_size != FIELD_DIMENSIONS:
        raise ValueError('Unexpected S02 architecture')
    model.eval().requires_grad_(False)
    cls, sep = tokenizer.cls_token_id, tokenizer.sep_token_id
    if cls is None or sep is None or cls == sep or tokenizer.num_special_tokens_to_add(pair=False) != 2:
        raise ValueError('Unexpected S02 tokenizer')

    def l2(vector):
        norm = np.linalg.norm(vector, axis=-1, keepdims=True)
        return np.divide(vector, norm, out=np.zeros_like(vector), where=norm > 0)

    def field(text, maximum):
        vector = np.zeros(FIELD_DIMENSIONS, dtype=np.float32)
        if not text.strip():
            return vector
        ids = tokenizer(text, add_special_tokens=False, truncation=False, verbose=False)['input_ids']
        # R3 sorts chunks by length before FP32 accumulation and R5 encodes one chunk at a time.
        ranges = sorted(chunk_ranges(len(ids), maximum), key=lambda pair: pair[1] - pair[0])
        with torch.inference_mode():
            for start, end in ranges:
                tokens = torch.tensor([[cls, *ids[start:end], sep]], dtype=torch.long)
                hidden = model(input_ids=tokens, attention_mask=torch.ones_like(tokens),
                               token_type_ids=torch.zeros_like(tokens)).last_hidden_state
                pooled = torch.nn.functional.normalize(hidden[:, 0, :].float(), p=2, dim=1)
                vector += pooled.numpy()[0] * (end - start)
        return l2(vector)

    def encode(subject, text):
        return l2(np.concatenate((field(subject, 1), field(text, 4)))).tolist()

    return encode


class EncoderProcess:
    """The demo serializes requests so each reply belongs to the current ticket."""

    def __init__(self, *, linux_probe=False):
        self.linux_probe = linux_probe
        self.process = None
        self.replies = None

    def receive(self, timeout):
        try:
            line = self.replies.get(timeout=timeout)
        except Empty:
            raise TimeoutError('Endava encoder response timed out') from None
        if not line:
            raise RuntimeError('Endava encoder exited')
        result = json.loads(line)
        if 'error' in result:
            raise RuntimeError('Endava encoder failed: ' + result['error'])
        return result

    def start(self):
        default = Path.home() / 'venvs/polaris-semantic/Scripts/python.exe'
        python = Path(os.environ.get('POLARIS_DEMO_ENCODER_PYTHON', str(default)))
        if not python.is_absolute() or not python.is_file():
            raise ValueError('Set POLARIS_DEMO_ENCODER_PYTHON to the pinned semantic interpreter')
        args = [str(python), '-B', '-I', '-u', str(Path(__file__).resolve())]
        if self.linux_probe:
            args.append('--linux-probe')
        process = subprocess.Popen(args,
            cwd=ROOT, env={**os.environ, **OFFLINE}, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL, text=True, encoding='utf-8', bufsize=1,
            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        self.process = process
        replies = self.replies = Queue()

        def read():
            try:
                with process.stdout as stream:
                    for line in stream:
                        replies.put(line)
            finally:
                replies.put(None)

        Thread(target=read, daemon=True).start()
        if self.receive(90) != {'ready': SNAPSHOT_SHA}:
            raise ValueError('Unexpected Endava encoder handshake')

    def __call__(self, subject, text):
        try:
            if self.process is None:
                self.start()
            self.process.stdin.write(json.dumps({'subject': subject, 'text': text}, ensure_ascii=True) + '\n')
            self.process.stdin.flush()
            return self.receive(15)['embedding']
        except Exception:
            self.close()
            raise

    def close(self):
        process, self.process = self.process, None
        if process is None:
            return
        with suppress(BrokenPipeError):
            process.stdin.close()
        try:
            process.wait(timeout=2)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()


if __name__ == '__main__':
    os.environ.update(OFFLINE)
    output = sys.stdout

    def send(message):
        print(json.dumps(message, allow_nan=False), file=output, flush=True)

    try:
        if sys.argv[1:] not in ([], ['--linux-probe']):
            raise ValueError('Invalid encoder invocation')
        with redirect_stdout(sys.stderr):
            encode = load_encoder(linux_probe=sys.argv[1:] == ['--linux-probe'])
        send({'ready': SNAPSHOT_SHA})
        for line in sys.stdin:
            with redirect_stdout(sys.stderr):
                vector = encode(**json.loads(line))
            send({'embedding': vector})
    except Exception as error:
        send({'error': str(error) if isinstance(error, ValueError) else type(error).__name__})
        raise SystemExit(1) from None
