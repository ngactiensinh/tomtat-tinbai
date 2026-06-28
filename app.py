"""
Ứng dụng Tóm tắt tin bài cho Zalo OA & Fanpage
Ban Tuyên giáo và Dân vận Tỉnh ủy Tuyên Quang
"""

import re
import html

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

VN_UPPER = "A-ZÀÁẢÃẠĂẰẮẲẴẶÂẦẤẨẪẬÈÉẺẼẸÊỀẾỂỄỆÌÍỈĨỊÒÓỎÕỌÔỒỐỔỖỘƠỜỚỞỠỢÙÚỦŨỤƯỪỨỬỮỰỲÝỶỸỴĐ"
VN_LOWER = "a-zàáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵđ"
ENTITY_PATTERN = re.compile(rf"[{VN_UPPER}][{VN_LOWER}]+(?:\s+[{VN_UPPER}][{VN_LOWER}]+){{1,4}}")


# ============================================================
# TIỆN ÍCH
# ============================================================
def get_client() -> Anthropic:
    api_key = st.secrets.get("ANTHROPIC_API_KEY", None)
    if not api_key:
        api_key = st.sidebar.text_input(
            "Anthropic API Key", type="password",
            help="Chưa cấu hình trong Secrets. Nhập tạm ở đây để test.",
        )
    if not api_key:
        st.info(
            "👋 Cần cấu hình **ANTHROPIC_API_KEY** trong Settings → Secrets "
            "của Streamlit Cloud, hoặc nhập tạm ở thanh bên trái."
        )
        st.stop()
    return Anthropic(api_key=api_key)


def extract_candidate_entities(text: str) -> list[str]:
    found = ENTITY_PATTERN.findall(text)
    seen, result = set(), []
    for f in found:
        key = f.strip()
        if key not in seen and len(key) > 3:
            seen.add(key)
            result.append(key)
    return result


def fetch_article(url: str) -> tuple[str | None, str | None]:
    downloaded = trafilatura.fetch_url(url)
    if not downloaded:
        return None, None
    metadata = trafilatura.extract_metadata(downloaded)
    title    = metadata.title if metadata else None
    content  = trafilatura.extract(
        downloaded, include_comments=False, include_tables=False
    )
    return title, content


def summarize(client: Anthropic, source_text: str) -> str:
    resp = client.messages.create(
        model=MODEL,
        max_tokens=1024,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": f"Tóm tắt bài viết sau:\n\n{source_text}"}],
    )
    return resp.content[0].text.strip()


def find_suspicious_entities(source_text: str, summary: str) -> list[str]:
    """Tìm các cụm từ trong tóm tắt KHÔNG xuất hiện nguyên văn trong bài gốc."""
    summary_entities = extract_candidate_entities(summary)
    # Sắp xếp từ dài → ngắn để tránh replace nhầm cụm ngắn trước
    suspicious = [e for e in summary_entities if e not in source_text]
    return sorted(suspicious, key=len, reverse=True)


def highlight_suspicious(text: str, suspicious: list[str]) -> str:
    """
    Trả về HTML của bản tóm tắt, trong đó các cụm từ đáng ngờ được
    bôi nền đỏ nhạt + chữ đậm để dễ nhận ra.
    """
    # Escape HTML trước để tránh XSS / lỗi render
    escaped = html.escape(text)

    for phrase in suspicious:
        escaped_phrase = html.escape(phrase)
        highlighted = (
            f'<mark style="background:#FFD0D0;color:#7B0000;'
            f'font-weight:700;border-radius:3px;padding:1px 3px;">'
            f'{escaped_phrase}</mark>'
        )
        # Thay thế toàn bộ lần xuất hiện, phân biệt hoa/thường
        escaped = escaped.replace(escaped_phrase, highlighted)

    # Giữ xuống dòng
    escaped = escaped.replace("\n", "<br>")
    return escaped


def clear_result():
    for k in ("last_summary", "last_suspicious"):
        st.session_state.pop(k, None)


# ============================================================
# GIAO DIỆN
# ============================================================
st.title("📰 Tóm tắt tin bài cho Zalo OA & Fanpage")
st.caption("Ban Tuyên giáo và Dân vận Tỉnh ủy Tuyên Quang")

client = get_client()

title_input = st.text_input(
    "Tiêu đề bài viết",
    value=st.session_state.get("article_title", ""),
    placeholder="Nhập hoặc chỉnh sửa tiêu đề bài viết...",
    key="title_field",
)
st.session_state["article_title"] = title_input

st.divider()

tab_text, tab_url = st.tabs(["📋 Dán văn bản", "🔗 Dán link bài báo"])
source_text = ""

with tab_text:
    pasted = st.text_area(
        "Dán nội dung bài viết gốc",
        height=300,
        key="paste_area",
        on_change=clear_result,
    )
    if pasted.strip():
        source_text = pasted

with tab_url:
    url = st.text_input("Dán link bài báo", key="url_input")

    if url and st.button("🔗 Lấy nội dung từ link"):
        with st.spinner("Đang tải bài viết..."):
            fetched_title, fetched_content = fetch_article(url)

        if fetched_content:
            st.session_state["fetched_text"] = fetched_content
            st.session_state.pop("fetched_area", None)
            if fetched_title:
                st.session_state["article_title"] = fetched_title
                st.session_state.pop("title_field", None)
            clear_result()
            st.rerun()
        else:
            st.error(
                "Không lấy được nội dung từ link này (trang có thể chặn bot "
                "hoặc cấu trúc lạ). Vui lòng dán văn bản trực tiếp ở tab bên."
            )

    if "fetched_text" in st.session_state:
        edited = st.text_area(
            "Nội dung đã lấy được — kiểm tra/chỉnh sửa trước khi tóm tắt",
            value=st.session_state["fetched_text"],
            height=300,
            key="fetched_area",
            on_change=clear_result,
        )
        if edited.strip():
            source_text = edited

st.divider()

if st.button("✨ Tóm tắt ngay", type="primary", disabled=not source_text.strip()):
    with st.spinner("Đang tóm tắt..."):
        summary    = summarize(client, source_text)
        suspicious = find_suspicious_entities(source_text, summary)
    st.session_state["last_summary"]    = summary
    st.session_state["last_suspicious"] = suspicious

if "last_summary" in st.session_state:
    st.subheader("Bản tóm tắt")

    title_val   = st.session_state.get("article_title", "").strip()
    summary_val = st.session_state["last_summary"]
    suspicious  = st.session_state.get("last_suspicious", [])

    # --- Ô copy (plain text) ---
    output = f"{title_val.upper()}\n\n{summary_val}" if title_val else summary_val
    st.text_area(
        "Kết quả — bấm vào ô rồi Ctrl+A, Ctrl+C để copy toàn bộ",
        value=output,
        height=280,
        key="result_area",
    )

    if not title_val:
        st.caption("💡 Điền tiêu đề ở ô phía trên để tiêu đề hiển thị IN HOA "
                   "ở đầu bản tóm tắt.")

    st.divider()

    # --- Kết quả kiểm tra entity ---
    if suspicious:
        st.markdown(
            f"⚠️ **Phát hiện {len(suspicious)} cụm từ cần kiểm tra** — "
            "bôi đỏ trong bản xem bên dưới, có thể là tên/chức danh/địa danh "
            "bị AI thay đổi so với bài gốc:"
        )

        # Badges cho từng cụm từ nghi ngờ
        badges_html = " ".join(
            f'<span style="display:inline-block;background:#FFD0D0;color:#7B0000;'
            f'font-weight:700;border-radius:4px;padding:3px 10px;margin:3px 4px 3px 0;'
            f'font-size:0.9rem;border:1px solid #f5a5a5;">{html.escape(s)}</span>'
            for s in suspicious
        )
        st.markdown(badges_html, unsafe_allow_html=True)

        # Bản xem có bôi màu
        st.markdown("**Bản xem với vị trí bôi đỏ:**")
        highlighted_html = highlight_suspicious(summary_val, suspicious)
        title_html = (
            f'<p style="font-weight:800;font-size:1rem;margin-bottom:0.8rem;">'
            f'{html.escape(title_val.upper())}</p>'
            if title_val else ""
        )
        st.markdown(
            f"""
            <div style="background:#FFFBFB;border:1px solid #F5A5A5;border-left:4px solid #C8102E;
                        border-radius:8px;padding:1.2rem 1.4rem;line-height:1.9;font-size:0.95rem;">
                {title_html}
                {highlighted_html}
            </div>
            <p style="color:#888;font-size:0.78rem;margin-top:0.5rem;">
            ⚠️ Cảnh báo tự động dựa trên dò cụm từ viết hoa — có thể báo nhầm một số
            trường hợp. Vui lòng đọc lại bằng mắt và đối chiếu với bài gốc trước khi đăng.
            </p>
            """,
            unsafe_allow_html=True,
        )
    else:
        st.success(
            "✅ Không phát hiện tên/cụm từ lạ so với bài gốc. "
            "Dù vậy vẫn nên đọc lại một lượt trước khi đăng."
        )
