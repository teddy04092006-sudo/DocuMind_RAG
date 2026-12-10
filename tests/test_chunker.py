from core.chunker import CHUNK_SIZE, OVERLAP, chunk_pages, is_heading, split_with_overlap


def test_heading_detection():
    assert is_heading("Điều 3. Điều kiện dự thi")
    assert is_heading("2. API Gateway và xác thực")
    assert is_heading("# Tiêu đề")
    assert not is_heading("Điều kiện để thi là phải đi học đủ.")
    assert not is_heading("1. Sản phẩm phải còn nguyên tem.")


def test_chunk_size_overlap_and_metadata():
    text = "Chương I. Quy định chung\n" + " ".join(f"Câu số {i} nói về quy định." for i in range(120))
    chunks = chunk_pages([(3, text)], 7, "a.txt")
    assert len(chunks) > 3
    for c in chunks:
        assert len(c["content"]) <= CHUNK_SIZE + OVERLAP + 5
        assert c["document_id"] == 7 and c["file_name"] == "a.txt" and c["page_number"] == 3
        assert c["section_title"] == "Chương I. Quy định chung"
    assert chunks[0]["content"][-20:].strip().split()[-1] in chunks[1]["content"]


def test_short_text_single_chunk():
    assert len(split_with_overlap("Một đoạn ngắn gọn.")) == 1
