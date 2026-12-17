import fitz
import streamlit as st

st.set_page_config(page_title="Bill Tamper Test Generator")
st.title("Bill Tamper Test Generator — Stealth Mode")
st.caption("For tamper-detection testing only. Use copies of your own bills.")

pdf_file = st.file_uploader("Upload a copy of your bill (PDF)", type=["pdf"])
if pdf_file:
    raw = pdf_file.read()
    orig_md = fitz.open(stream=raw, filetype="pdf").metadata
    was_linearized = b"/Linearized" in raw[:2048]
    doc = fitz.open(stream=raw, filetype="pdf")
    page_no = st.selectbox("Page", range(len(doc)))
    page = doc[page_no]

    spans = []
    for b in page.get_text("dict")["blocks"]:
        for l in b.get("lines", []):
            for s in l["spans"]:
                if s["text"].strip():
                    spans.append(s)

    def rgb(c):
        return ((c >> 16 & 255) / 255, (c >> 8 & 255) / 255, (c & 255) / 255)

    if spans:
        labels = [f'{i}: {s["text"]!r}' for i, s in enumerate(spans)]
        idx = st.selectbox("Text field to change", range(len(spans)), format_func=lambda i: labels[i])
        new_text = st.text_input("Replacement text", value=spans[idx]["text"])
        if st.button("Apply stealth edit"):
            s = spans[idx]
            rect = fitz.Rect(s["bbox"])
            size = s["size"]
            color = rgb(s["color"])

            # match page's existing font resource so pdffonts shows no new font
            res_name = None
            for f in page.get_fonts(full=True):
                base = f[3].split("+")[-1].lower()
                if base == s["font"].lower():
                    res_name = f[4]
                    break

            # redact without painting a box
            page.add_redact_annot(rect, fill=False)
            page.apply_redactions()

            # scale replacement text so its width matches the original span width
            ref_name = res_name or ("helv" if s["font"].lower().startswith("helv") else "helv")
            try:
                w_new = fitz.get_text_length(new_text, fontname="helv", fontsize=size)
                if w_new > rect.width and rect.width > 0:
                    size = max(size * rect.width / w_new, size * 0.6)
            except Exception:
                pass

            page.insert_text(
                fitz.Point(s["origin"]),
                new_text,
                fontname=res_name or "helv",
                fontsize=size,
                color=color,
                overlay=True,
            )
            st.session_state["edited"] = True
            st.success(f"Replaced {s['text']!r} → {new_text!r}. Download below.")
    else:
        st.warning("No text layer (scanned bill). Use raster mode below or a raster editor.")

    if st.session_state.get("edited"):
        doc.set_metadata(orig_md)   # restore original Creator/Producer/dates
        out = doc.tobytes(garbage=4, deflate=True, clean=True, linear=was_linearized)
        st.download_button(
            "Download stealth-tampered PDF",
            out,
            file_name="bill_tampered.pdf",
            mime="application/pdf",
        )
        st.caption(f"Original linearized flag preserved: {was_linearized}")