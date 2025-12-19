import json, re, math
from pathlib import Path
import streamlit as st

# ===============================
# SAYFA AYARLARI (TEK KERE)
# ===============================
st.set_page_config(
    page_title="Ben Sinope — Ziyaretçi Soru Asistanı",
    page_icon="🌊",
    layout="wide"
)

# ===============================
# TEMA / RENKLER
# ===============================
st.markdown(
    """
    <style>
    .stApp {
        background-color: #0e1117;
        color: #e6edf3;
    }

    h1, h2, h3 {
        color: #8cc8ff;
    }

    label, .stTextInput label, .stSlider label {
        color: #e6edf3;
    }
    </style>
    """,
    unsafe_allow_html=True
)

# ===============================
# VERİ YOLU
# ===============================
DATA_PATH = Path(__file__).with_name("sinope_bilgi_havuzu.json")

# ===============================
# METİN İŞLEME FONKSİYONLARI
# ===============================
def norm_tr(s: str) -> str:
    s = s.lower()
    s = s.replace("ı", "i").replace("İ", "i")
    s = re.sub(r"[^\w\sçğıöşü]", " ", s, flags=re.UNICODE)
    s = re.sub(r"\s+", " ", s).strip()
    return s

def tokens(s: str):
    return [t for t in norm_tr(s).split() if t]

def keyword_list(s: str):
    out = []
    for p in s.split(","):
        out.extend(tokens(p.strip()))
    return out

def cosine_like(a, b):
    if not a or not b:
        return 0.0
    fa, fb = {}, {}
    for t in a: fa[t] = fa.get(t, 0) + 1
    for t in b: fb[t] = fb.get(t, 0) + 1
    dot = sum(fa.get(t,0) * fb.get(t,0) for t in set(fa) | set(fb))
    na = math.sqrt(sum(v*v for v in fa.values()))
    nb = math.sqrt(sum(v*v for v in fb.values()))
    return dot / (na*nb) if na and nb else 0.0

# ===============================
# VERİ YÜKLEME
# ===============================
@st.cache_data
def load_data():
    with open(DATA_PATH, "r", encoding="utf-8") as f:
        return json.load(f)

data = load_data()

# ===============================
# BAŞLIK + GÖRSEL (TAM ORTA)
# ===============================

left, center, right = st.columns([3, 2, 3])

with center:
    st.image("harita.jpg", width=500)
    st.markdown(
        "<h2 style='text-align:center;'>🌊 Ben Sinope — Ziyaretçi Soru Asistanı</h2>",
        unsafe_allow_html=True
    )

st.caption(
    "Soru yazın; sistem bilgi havuzundaki en uygun başlığı bulur ve "
    "‘Ben Sinope’ anlatısını üretir."
)

# ===============================
# GİRİŞ ALANI
# ===============================
col1, col2 = st.columns([2, 1], gap="large")

with col1:
    q = st.text_input(
        "Ziyaretçi sorusu",
        placeholder="Örn: Sinop surları neden bu kadar önemli?"
    )
    topk = st.slider("Kaç öneri gösterilsin?", 1, 5, 3)

with col2:
    st.markdown("**İpuçları**")
    st.markdown(
        "- Soruyu doğal dilde yaz.\n"
        "- İstersen anahtar kelime ekle.\n"
        "- Sonuçlar benzerlik puanına göre sıralanır."
    )

# ===============================
# EŞLEŞTİRME
# ===============================
def rank(question: str):
    qt = tokens(question)
    scored = []
    for rec in data:
        base = (
            keyword_list(rec.get("Anahtar Kelimeler","")) +
            tokens(rec.get("Ziyaretçi Soru Örnekleri",""))
        )
        score = cosine_like(qt, base)
        scored.append((score, rec))
    scored.sort(key=lambda x: x[0], reverse=True)
    return scored

# ===============================
# SONUÇLAR
# ===============================
if q:
    scored = rank(q)
    best_score, best = scored[0]

    st.subheader("✅ En Uygun Eşleşme")
    st.markdown(
        f"**ID:** {best.get('ID')}  |  "
        f"**Dönem:** {best.get('Dönem')}  |  "
        f"**Kaynak:** {best.get('Kaynak')}  |  "
        f"**Eşleşme puanı:** {best_score:.2f}"
    )

    st.markdown("### Yapay Zekâ Cevabı")
    st.markdown(best.get("Yapay Zekâ Cevabı","").replace("\n", "\n\n"))

    st.divider()
    st.subheader("🔎 Alternatif Öneriler")

    for i, (s, rec) in enumerate(scored[1:1+topk], start=1):
        with st.expander(
            f"{i}. ID {rec.get('ID')} — {rec.get('Dönem')} (puan {s:.2f})"
        ):
            st.markdown(
                f"**Ziyaretçi Soru Örneği:** {rec.get('Ziyaretçi Soru Örnekleri')}"
            )
            st.markdown(rec.get("Yapay Zekâ Cevabı","").replace("\n", "\n\n"))

else:
    st.info("Başlamak için yukarıya bir soru yaz.")
    st.markdown("**Örnek sorular:**")
    st.markdown(
        "- Sinop’un limanları ve tersanesi neden önemliydi?\n"
        "- 1853 Sinop Baskını neden dönüm noktasıdır?\n"
        "- Sinop surları şehir planını nasıl etkiledi?"
    )
