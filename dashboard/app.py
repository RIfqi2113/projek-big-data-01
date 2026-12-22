from pathlib import Path
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

DATA = Path(__file__).parent / "data"
WARNA = "#0F6E6E"
st.set_page_config(page_title="Konversi Toko Online", page_icon="🛒", layout="wide")

@st.cache_data
def baca(nama):
    berkas = DATA / f"{nama}.csv"
    if not berkas.exists():
        st.error(f"Berkas data/{nama}.csv belum ada. Salin isi folder curated dari Drive ke folder data.")
        st.stop()
    return pd.read_csv(berkas)

def angka(x):
    return f"{x:,.0f}".replace(",", ".")

def persen(x):
    return f"{x:.2f}%".replace(".", ",")

def tampil(fig, tinggi=420):
    fig.update_layout(height=tinggi, margin=dict(l=10, r=10, t=50, b=10))
    st.plotly_chart(fig)

st.title("Perilaku pengunjung dan konversi toko online")
st.caption("Data REES46, Oktober–November 2019, diolah dengan PySpark")
hal = st.sidebar.radio("Halaman", ["Ringkasan", "Kategori dan merek", "Waktu dan harga",
                                   "Segmentasi pembeli", "Kinerja dan data"])

if hal == "Ringkasan":
    a = baca("funnel_overall").iloc[0]
    k = st.columns(4)
    k[0].metric("Sesi melihat produk", angka(a["view"]))
    k[1].metric("Sesi membeli", angka(a["purchase"]))
    k[2].metric("Konversi", persen(a["konversi"]))
    k[3].metric("Keranjang ditinggalkan", persen(a["abandonment"]))
    fig = go.Figure(go.Funnel(y=["View", "Cart", "Purchase"],
                              x=[a["view"], a["cart"], a["purchase"]],
                              textinfo="value+percent initial", marker_color=WARNA))
    fig.update_layout(title="Funnel tingkat sesi")
    tampil(fig)
    n = baca("anomali").iloc[0, 0]
    st.info(f"{angka(n)} sesi membeli tanpa view atau cart pada sesi yang sama. "
            "Sesi ini tidak masuk hitungan funnel.")
    st.subheader("Perbandingan bulanan")
    st.dataframe(baca("funnel_by_month"), hide_index=True)

elif hal == "Kategori dan merek":
    pilih = st.radio("Kelompokkan menurut", ["Kategori", "Merek"], horizontal=True)
    nama, kol = (("funnel_by_category", "category_main") if pilih == "Kategori"
                 else ("funnel_by_brand", "brand"))
    ukuran = st.selectbox("Ukuran", ["konversi", "view_ke_cart", "cart_ke_purchase", "abandonment"],
                          format_func=lambda s: s.replace("_", " ").capitalize() + " (%)")
    t = baca(nama)
    n = st.slider("Jumlah kelompok (view terbanyak)", 5, min(30, max(6, len(t))), 10)
    atas = t.nlargest(n, "view").sort_values(ukuran)
    fig = px.bar(atas, x=ukuran, y=kol, orientation="h", color_discrete_sequence=[WARNA],
                 hover_data=["view", "cart", "purchase"])
    tampil(fig, 180 + 28 * len(atas))
    st.dataframe(t, hide_index=True)

elif hal == "Waktu dan harga":
    zona = st.radio("Zona waktu", ["UTC", "WIB"], horizontal=True)
    t = baca("funnel_by_hour_dow").copy()
    if zona == "WIB":
        t["jam"] += 7
        t.loc[t["jam"] >= 24, "hari"] = t["hari"] % 7 + 1
        t["jam"] %= 24
    peta = t.pivot(index="hari", columns="jam", values="konversi")
    hari = ["Min", "Sen", "Sel", "Rab", "Kam", "Jum", "Sab"]
    fig = px.imshow(peta.values, x=list(peta.columns), y=[hari[i - 1] for i in peta.index],
                    color_continuous_scale="Teal", aspect="auto",
                    labels=dict(x=f"Jam ({zona})", y="Hari", color="Konversi (%)"))
    fig.update_layout(title="Konversi menurut hari dan jam")
    tampil(fig)
    h = baca("funnel_by_price_bin")
    fig = px.bar(h, x="rentang", y="konversi", color_discrete_sequence=[WARNA],
                 title="Konversi menurut rentang harga")
    tampil(fig, 360)
    q = baca("kuartil_harga")
    st.caption("Batas kuartil harga: " + ", ".join(f"{r.batas} = {r.harga}" for r in q.itertuples()))

elif hal == "Segmentasi pembeli":
    p = baca("rfm_cluster_summary")
    st.dataframe(p, hide_index=True)
    banding = p.melt("klaster", ["persen_pengguna", "persen_monetary"], "ukuran", "persen")
    banding["klaster"] = banding["klaster"].astype(str)
    tampil(px.bar(banding, x="klaster", y="persen", color="ukuran", barmode="group",
                  title="Porsi pembeli dan porsi belanja"), 360)
    if (DATA / "rfm_cluster_sample.csv").exists():
        s = baca("rfm_cluster_sample").copy()
        s["klaster"] = s["klaster"].astype(str)
        tampil(px.scatter(s, x="R", y="M", color="klaster", log_y=True, opacity=0.5,
                          title="Sampel pembeli: Recency dan Monetary"))
    k = baca("kmeans_k_selection")
    kiri, kanan = st.columns(2)
    with kiri:
        tampil(px.line(k, x="k", y="wssse", markers=True, title="Elbow (WSSSE)"), 320)
    with kanan:
        tampil(px.line(k, x="k", y="silhouette", markers=True, title="Silhouette"), 320)
    st.caption("Jumlah klaster dipilih dari nilai silhouette tertinggi dengan syarat minimal 3 klaster.")

else:
    for judul, nama in [("Waktu dan memori tiap tahap", "performance_log"),
                        ("Uji jumlah core", "uji_core"),
                        ("Uji kebenaran Spark dan pandas", "uji_kebenaran"),
                        ("Pembersihan data", "pembersihan"),
                        ("Ukuran berkas (GB)", "ukuran_berkas")]:
        st.subheader(judul)
        st.dataframe(baca(nama), hide_index=True)
