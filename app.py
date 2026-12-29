
import io
import re
import shutil
import streamlit as st
import pytesseract
from PIL import Image, ImageFilter

# Tesseract configuration for cloud deployment
pytesseract.pytesseract.tesseract_cmd = (
    shutil.which("tesseract") or "tesseract"
)

st.set_page_config(
    page_title="PII Protection",
    page_icon="🛡️",
    layout="wide"
)

patterns = {
    "Phone": r"\b[6-9]\d{4}[ -]?\d{5}\b",
    "Email": r"[\w.+-]+@[\w-]+\.[\w.-]*\w",
    "PAN": r"\b[A-Z]{5}\d{4}[A-Z]\b",
    "Aadhaar": r"\b\d{4} ?\d{4} ?\d{4}\b",
}

if "step" not in st.session_state:
    st.session_state.step = 1


def go(step):
    st.session_state.step = step
    st.rerun()


# Top banner and progress bar
st.markdown("""
<div style="background:linear-gradient(135deg,#0b5cad,#1b2f6b);
            color:white;padding:28px;border-radius:16px;
            text-align:center">
  <h1 style="color:white;margin:0">
    🛡️ AI-Based Personal Information Protection
  </h1>
  <p style="margin:8px 0 0">
    Hide private details before you share a picture
  </p>
</div>
""", unsafe_allow_html=True)

names = ["Upload", "Review", "Download"]
step = st.session_state.step

st.progress(step / 3, text=f"Step {step} of 3: {names[step - 1]}")


# Screen 1: Upload
if step == 1:
    left, right = st.columns([2, 1], gap="large")

    with left:
        uploaded_file = st.file_uploader(
            "Choose an image",
            type=["png", "jpg", "jpeg"]
        )

        if uploaded_file is not None:
            st.image(uploaded_file, width=350)

            if st.button("🔍 Scan this file", type="primary"):
                with st.spinner("Scanning..."):
                    st.session_state.image = (
                        Image.open(uploaded_file).convert("RGB")
                    )
                    st.session_state.text = (
                        pytesseract.image_to_string(
                            st.session_state.image
                        )
                    )
                go(2)

    with right:
        st.info(
            "**We look for**\n\n"
            "📱 Phone numbers\n\n"
            "✉️ Email addresses\n\n"
            "🧾 PAN\n\n"
            "🪪 Aadhaar"
        )


# Screen 2: Review
elif step == 2:
    found = []

    for name, pattern in patterns.items():
        for value in re.findall(pattern, st.session_state.text):
            found.append((name, value))

    left, right = st.columns([3, 2], gap="large")

    with left:
        st.image(st.session_state.image)

    with right:
        st.metric("Private details found", len(found))

        for name, value in found:
            st.error(f"**{name}:** {value}")

        if not found:
            st.info(
                "Nothing was detected. Check the picture yourself too."
            )

        if st.button("🔒 Protect file", type="primary"):
            go(3)

        if st.button("← Back"):
            go(1)


# Screen 3: Download
else:
    values = []

    for pattern in patterns.values():
        values += re.findall(pattern, st.session_state.text)

    image = st.session_state.image.copy()

    data = pytesseract.image_to_data(
        image,
        output_type=pytesseract.Output.DICT
    )

    blurs = 0

    for i, word in enumerate(data["text"]):
        if len(word) >= 4 and any(
            word in value or value in word for value in values
        ):
            x = data["left"][i]
            y = data["top"][i]
            w = data["width"][i]
            h = data["height"][i]

            area = (
                max(0, x - 3),
                max(0, y - 3),
                min(image.width, x + w + 3),
                min(image.height, y + h + 3)
            )

            blurred = image.crop(area).filter(
                ImageFilter.GaussianBlur(max(8, h // 2))
            )

            image.paste(blurred, area)
            blurs += 1

    if blurs:
        st.success(
            "Your protected picture is ready. Check it before sharing."
        )
    else:
        st.warning(
            "Nothing was blurred. Check the picture before sharing it."
        )

    before, after = st.columns(2)

    before.image(
        st.session_state.image,
        caption="Before"
    )

    after.image(
        image,
        caption="After"
    )

    file = io.BytesIO()
    image.save(file, "PNG")

    st.download_button(
        "⬇️ Download protected image",
        file.getvalue(),
        "protected.png",
        "image/png",
        type="primary"
    )

    if st.button("Scan another file"):
        go(1)
