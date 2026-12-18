from doctimeproof.db.hashing import calculate_hash


def test_hashing(tmp_path):
    file_path = tmp_path / "test.txt"
    file_path.write_bytes(b"abc")

    result = calculate_hash(file_path)
    assert result.hex() == (
        "ba7816bf8f01cfea414140de5dae2223" "b00361a396177a9cb410ff61f20015ad"
    )
