import fitz
import streamlit as st

st.set_page_config(page_title="PDF Tamper Test Generator")
st.title("PDF Tamper Test Generator")
st.caption("For tamper-detection testing only. Use copies of authorized PDFs.")

pdf_file = st.file_uploader("Upload a copy of your bill (PDF)", type=["pdf"])
if pdf_file:
    raw = pdf_file.read()
    doc = fitz.open(stream=raw, filetype="pdf")
    page_no = st.selectbox("Page", range(len(doc)))
    page = doc[page_no]

    spans = []
    for block in page.get_text("dict")["blocks"]:
        for line in block.get("lines", []):
            for span in line["spans"]:
                if span["text"].strip():
                    spans.append(span)

    def rgb(color):
        return (
            (color >> 16 & 255) / 255,
            (color >> 8 & 255) / 255,
            (color & 255) / 255,
        )

    if spans:
        labels = [
            f'{i}: {span["text"]!r}'
            for i, span in enumerate(spans)
        ]
        idx = st.selectbox(
            "Text field to change",
            range(len(spans)),
            format_func=lambda i: labels[i],
        )
        new_text = st.text_input("Replacement text", value=spans[idx]["text"])
        if st.button("Apply edit"):
            span = spans[idx]
            rect = fitz.Rect(span["bbox"])
            size = span["size"]
            color = rgb(span["color"])

            page.add_redact_annot(rect, fill=False)
            page.apply_redactions()

            try:
                new_width = fitz.get_text_length(
                    new_text,
                    fontname="helv",
                    fontsize=size,
                )
                if new_width > rect.width and rect.width > 0:
                    size = max(size * rect.width / new_width, size * 0.6)
            except Exception:
                pass

            page.insert_text(
                fitz.Point(span["origin"]),
                new_text,
                fontname="helv",
                fontsize=size,
                color=color,
                overlay=True,
            )
            st.session_state["edited"] = True
            st.success(f"Replaced {span['text']!r} -> {new_text!r}.")
    else:
        st.warning("No text layer was found in this page.")

    if st.session_state.get("edited"):
        output = doc.tobytes(
            garbage=4,
            deflate=True,
            clean=True,
        )
        st.download_button(
            "Download edited PDF",
            output,
            file_name="bill_test.pdf",
            mime="application/pdf",
        )
