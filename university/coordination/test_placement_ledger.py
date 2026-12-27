"""Lossless compression, decompression bounds and altered payload detection."""
from copy import deepcopy

import pytest

from ..campus.schema import Invalid
from .placement_ledger import pack, unpack


def test_exact_reconstruction_and_changed_size():
    result = dict(log=dict(account="A"), summary=dict(K=2), table=[[2, 1]])
    packet = dict(result=result["summary"], proof=pack(result))
    assert unpack(packet) == result
    bad = deepcopy(packet)
    bad["proof"]["size"] -= 1
    with pytest.raises(Invalid):
        unpack(bad)
    bad = deepcopy(packet)
    bad["proof"]["hash"] = "incorrect"
    with pytest.raises(Invalid):
        unpack(bad)
