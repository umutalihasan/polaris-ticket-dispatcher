"""Проверенное ядро SupCon; импорт только в semantic Python, без обучения."""
import hashlib
import math
from pathlib import Path
import torch
import torch.nn.functional as F
from src.ml.research_r3_encoder import bert_batch
from src.ml.research_r6_neural import MAX_LENGTH

def _source(name, pin):
    data=Path(__file__).with_name(name).read_bytes()
    if hashlib.sha256(data).hexdigest()!=pin:
        raise ValueError('Loss source integrity mismatch: '+name)
    return data.decode('utf-8-sig')

CORE_SOURCE=_source('research_r66_d01_loss_source.txt','67827bd51a3ddc0ffcc424d965bd0ad459b36dfb93cf9710670b5d7c81d69561')
exec(compile(CORE_SOURCE,'<D01-tested-loss-core>','exec'))
UPDATE_SOURCE=_source('research_r66_d01_update_source.txt','b8ab44cd1d5ab31db250a9714af5dfae3f52d2c92bd23eba7d9c3ef6f1d12e48')
exec(compile(UPDATE_SOURCE,'<D01-update-adapter>','exec'))
