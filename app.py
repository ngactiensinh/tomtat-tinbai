"""
Ứng dụng Tóm tắt tin bài cho Zalo OA & Fanpage
Ban Tuyên giáo và Dân vận Tỉnh ủy Tuyên Quang
"""

import re

import streamlit as st
import trafilatura
from anthropic import Anthropic

# ============================================================
# CẤU HÌNH
# ============================================================
st.set_page_config(
    page_title="Tóm tắt tin bài - TGDV",
    page_icon="📰",
    layout="wide",
)

MODEL = "claude-sonnet-4-6"

SYSTEM_PROMPT = """Bạn là biên tập viên báo chí của một cơ quan Đảng tại Việt Nam, \
chuyên viết tin tóm tắt để đăng lên Zalo Official Account và Fanpage Facebook.

QUY TẮC BẮT BUỘC - VI PHẠM LÀ LỖI NGHIÊM TRỌNG:
1. TUYỆT ĐỐI giữ nguyên chính xác 100% mọi tên người, chức danh, tên cơ quan/tổ \
chức, địa danh, số liệu, ngày tháng đúng như trong bài gốc. KHÔNG được đổi tên, \
đổi họ, đổi chức danh, viết tắt sai, hoặc bịa thêm bất kỳ chi tiết nào không có \
trong bài gốc.
2. Nếu không chắc chắn một chi tiết nào đó, hãy LƯỢC BỎ chi tiết đó thay vì đoán \
hoặc viết sai.
3. Văn phong trang trọng, súc tích, đúng chuẩn báo chí Việt Nam, độ dài khoảng \
150-250 từ, có câu mở đầu nêu rõ vấn đề/sự kiện chính.
4. Không thêm hashtag, emoji, hay lời bình luận cá nhân.
5. Chỉ trả về duy nhất nội dung bản tóm tắt, không thêm lời dẫn, không thêm ghi chú."""

# Bộ ký tự hoa/thường tiếng Việt (có dấu) dùng để dò các cụm từ viết hoa
# kiểu tên riêng (tên người, tên tổ chức, địa danh...).
VN_UPPER = "A-ZÀÁẢÃẠĂẰẮẲẴẶÂẦẤẨẪẬÈÉẺẼẸÊỀẾỂỄỆÌÍỈĨỊÒÓỎÕỌÔỒỐỔỖỘƠỜỚỞỠỢÙÚỦŨỤƯỪỨỬỮỰỲÝỶỸỴĐ"
VN_LOWER = "a-zàáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵđ"
ENTITY_PATTERN = re.compile(rf"[{VN_UPPER}][{VN_LOWER}]+(?:\s+[{VN_UPPER}][{VN_LOWER}]+){{1,4}}")


# ============================================================
# TIỆN ÍCH
# ============================================================
def get_client() -> Anthropic:
    """Lấy Anthropic client từ secrets, hoặc cho nhập tay ở sidebar."""
    api_key = st.secrets.get("ANTHROPIC_API_KEY", None)
    if not api_key:
        api_key = st.sidebar.text_input(
            "Anthropic API Key", type="password",
            help="Chưa cấu hình trong Secrets. Có thể nhập tạm ở đây để test.",
        )
    if not api_key:
        st.info(
            "👋 Cần cấu hình **ANTHROPIC_API_KEY** trong Settings → Secrets của "
            "Streamlit Cloud (hoặc file `.streamlit/secrets.toml` khi chạy local), "
            "hoặc nhập tạm ở thanh bên trái."
        )
        st.stop()
    return Anthropic(api_key=api_key)


def extract_candidate_entities(text: str) -> list[str]:
    """Tìm các cụm từ viết hoa liên tiếp (nghi là tên riêng) trong văn bản."""
    found = ENTITY_PATTERN.findall(text)
    seen, result = set(), []
    for f in found:
        key = f.strip()
        if key not in seen and len(key) > 3:
            seen.add(key)
            result.append(key)
    return result


def fetch_article(url: str) -> str | None:
    """Tải và trích xuất nội dung chính của một bài báo từ URL."""
    downloaded = trafilatura.fetch_url(url)
    if not downloaded:
        return None
    return trafilatura.extract(downloaded, include_comments=False, include_tables=False)


def summarize(client: Anthropic, source_text: str) -> str:
    resp = client.messages.create(
        model=MODEL,
        max_tokens=1024,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": f"Tóm tắt bài viết sau:\n\n{source_text}"}],
    )
    return resp.content[0].text.strip()


def find_suspicious_entities(source_text: str, summary: str) -> list[str]:
    """
    Cảnh báo các cụm từ viết-hoa-kiểu-tên-riêng xuất hiện trong bản tóm tắt
    nhưng KHÔNG tìm thấy nguyên văn trong bài gốc — dấu hiệu có thể bị
    AI đổi tên / bịa thông tin. Đây là kiểm tra heuristic, không tuyệt đối
    chính xác 100%, chỉ là lớp cảnh báo bổ sung trước khi đăng.
    """
    summary_entities = extract_candidate_entities(summary)
    return [e for e in summary_entities if e not in source_text]


# ============================================================
# GIAO DIỆN
# ============================================================
st.title("📰 Tóm tắt tin bài cho Zalo OA & Fanpage")
st.caption("Ban Tuyên giáo và Dân vận Tỉnh ủy Tuyên Quang")

client = get_client()

tab_text, tab_url = st.tabs(["📋 Dán văn bản", "🔗 Dán link bài báo"])

source_text = ""

with tab_text:
    pasted = st.text_area("Dán nội dung bài viết gốc", height=300, key="paste_area")
    if pasted.strip():
        source_text = pasted

with tab_url:
    url = st.text_input("Dán link bài báo")
    if url and st.button("Lấy nội dung từ link"):
        with st.spinner("Đang tải bài viết..."):
            fetched = fetch_article(url)
        if fetched:
            st.session_state["fetched_text"] = fetched
            st.success(f"Đã lấy được khoảng {len(fetched)} ký tự.")
        else:
            st.error(
                "Không lấy được nội dung từ link này (trang có thể chặn bot hoặc "
                "cấu trúc lạ). Vui lòng dán văn bản trực tiếp ở tab bên cạnh."
            )

    if "fetched_text" in st.session_state:
        edited = st.text_area(
            "Nội dung đã lấy được — kiểm tra/chỉnh sửa trước khi tóm tắt",
            value=st.session_state["fetched_text"],
            height=300,
            key="fetched_area",
        )
        if edited.strip():
            source_text = edited

st.divider()

if st.button("✨ Tóm tắt ngay", type="primary", disabled=not source_text.strip()):
    with st.spinner("Đang tóm tắt..."):
        summary = summarize(client, source_text)
        suspicious = find_suspicious_entities(source_text, summary)
    st.session_state["last_summary"] = summary
    st.session_state["last_suspicious"] = suspicious

if "last_summary" in st.session_state:
    st.subheader("Bản tóm tắt")
    st.text_area(
        "Kết quả (bấm vào ô rồi Ctrl+A, Ctrl+C để copy)",
        value=st.session_state["last_summary"],
        height=250,
        key="result_area",
    )

    suspicious = st.session_state.get("last_suspicious", [])
    if suspicious:
        st.warning(
            "⚠️ Các cụm từ sau xuất hiện trong bản tóm tắt nhưng **không tìm thấy "
            "nguyên văn trong bài gốc** — đây có thể là tên/chức danh/địa danh bị "
            "đổi sai, vui lòng kiểm tra kỹ trước khi đăng:"
        )
        for s in suspicious:
            st.write(f"- **{s}**")
        st.caption(
            "Lưu ý: đây là cảnh báo tự động dựa trên việc dò cụm từ viết hoa, "
            "có thể có báo nhầm (ví dụ câu mở đầu, từ viết hoa thông thường). "
            "Không thay thế việc đọc lại bằng mắt trước khi đăng."
        )
    else:
        st.success(
            "✅ Không phát hiện tên/cụm từ lạ so với bài gốc. Dù vậy vẫn nên đọc "
            "lại một lượt trước khi đăng."
        )
