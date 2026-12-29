import json

import pytest
from conftest import ROOT
from make_examples import NAMES, example_file, made_up

from bulbctl import frame as fr


def test_crc8_against_its_published_check_value():
    assert fr.crc8(b"123456789") == 0xF4               # CRC-8/SMBUS, same polynomial and start


def test_fields(red):
    assert len(red) == 26
    assert fr.network(red).hex() == "c0de0001"
    assert fr.number(red) == 41
    assert len(fr.secret(red)) == 16


def test_uuids_swap_each_pair_and_come_back(red):
    uuids = fr.to_uuids(red)
    assert red[:4].hex() == "0bc0de00"
    assert [f"{u:04x}" for u in uuids[:2]] == ["c00b", "00de"]
    assert fr.from_uuids(uuids) == red


def test_advert_fills_the_31_bytes_exactly(red):
    advert = fr.advert(red)
    assert len(advert) == 31
    assert advert[:5].hex() == "0201011b03"
    assert advert[5:] == red


@pytest.mark.parametrize("new", [0, 1, 42, 255, 256, 3072, 0xFFFF])
def test_a_new_number_keeps_the_check_right(red, new):
    """The shortcut (correct the old check) must agree with computing the check again from scratch."""
    sent = fr.with_number(red, new)
    assert sent == made_up("red", new)
    assert fr.is_valid(sent)


def test_only_the_number_and_the_last_check_change(red):
    sent = fr.with_number(red, 0xABCD)
    assert [i for i in range(26) if sent[i] != red[i]] == [5, 6, 25]


def test_the_number_has_16_bits(red):
    with pytest.raises(ValueError):
        fr.with_number(red, 0x10000)


def test_one_flipped_bit_is_always_seen(red):
    """Except in the two low bits of the header, which are not in the sum."""
    for bit in range(26 * 8):
        broken = bytearray(red)
        broken[bit // 8] ^= 1 << bit % 8
        assert fr.is_valid(bytes(broken)) == (bit in (0, 1))


def test_the_example_file_is_the_made_up_one():
    assert json.loads((ROOT / "examples" / "made_up.json").read_text()) == example_file()
    assert set(example_file()["commands"]) == set(NAMES)
