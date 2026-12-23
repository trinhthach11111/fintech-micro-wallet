import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import math
from datetime import date
import database as db

# Khởi tạo database ngay khi mở app
db.init_db()

st.set_page_config(page_title="Ví Đầu Tư Vi Mô - Fintech App", layout="wide")

# --- CẤU HÌNH & HÀM HỖ TRỢ ---
def tinh_tien_le(so_tien, moc_lam_tron):
    if so_tien % moc_lam_tron == 0:
        return 0
    return math.ceil(so_tien / moc_lam_tron) * moc_lam_tron - so_tien

CAU_HINH_GOI = {
    "An toàn (5.5%/năm)": {"lai_suat": 0.055, "phan_bo": {"Quỹ trái phiếu": 70, "Tiền gửi ngắn hạn": 20, "ETF VN30": 10}},
    "Cân bằng (8.0%/năm)": {"lai_suat": 0.08, "phan_bo": {"Quỹ trái phiếu": 40, "ETF VN30": 45, "Vàng / Hàng hóa": 15}},
    "Tăng trưởng (11.0%/năm)": {"lai_suat": 0.11, "phan_bo": {"ETF VN30": 60, "Cổ phiếu tăng trưởng": 25, "Quỹ trái phiếu": 15}},
}

# --- QUẢN LÝ TRẠNG THÁI ĐĂNG NHẬP ---
if "user" not in st.session_state:
    st.session_state.user = None

# ==============================================================================
# MÀN HÌNH 1: ĐĂNG NHẬP / ĐĂNG KÝ (CHƯA ĐĂNG NHẬP)
# ==============================================================================
if st.session_state.user is None:
    st.title("💸 Ví Đầu Tư Vi Mô (Micro-Investing Wallet)")
    st.caption("Hệ thống tối ưu hóa dòng tiền vi mô, tự động gom tiền lẻ & Smart Auto-sweep")

    col_left, col_center, col_right = st.columns([1, 1.5, 1])
    with col_center:
        tab_login, tab_register = st.tabs(["🔐 Đăng nhập", "📝 Đăng ký tài khoản"])

        with tab_login:
            with st.form("form_login"):
                u_login = st.text_input("Tên đăng nhập")
                p_login = st.text_input("Mật khẩu", type="password")
                btn_login = st.form_submit_button("Đăng nhập", use_container_width=True)
            if btn_login:
                user_data = db.login_user(u_login, p_login)
                if user_data:
                    st.session_state.user = {
                        "id": user_data[0],
                        "username": user_data[1],
                        "so_du_ban_dau": user_data[2],
                        "moc_lam_tron": user_data[3],
                        "nguong_an_toan": user_data[4],
                        "bat_auto_sweep": bool(user_data[5]),
                        "goi_dau_tu": user_data[6],
                    }
                    st.rerun()
                else:
                    st.error("Sai tên đăng nhập hoặc mật khẩu!")

        with tab_register:
            with st.form("form_register"):
                u_reg = st.text_input("Chọn tên đăng nhập")
                p_reg = st.text_input("Chọn mật khẩu", type="password")
                p_reg2 = st.text_input("Nhập lại mật khẩu", type="password")
                btn_reg = st.form_submit_button("Tạo tài khoản", use_container_width=True)
            if btn_reg:
                if len(u_reg.strip()) < 3:
                    st.warning("Tên đăng nhập phải có ít nhất 3 ký tự.")
                elif len(p_reg) < 4:
                    st.warning("Mật khẩu phải có ít nhất 4 ký tự.")
                elif p_reg != p_reg2:
                    st.error("Mật khẩu nhập lại không khớp!")
                else:
                    ok, msg = db.register_user(u_reg, p_reg)
                    if ok:
                        st.success(msg)
                    else:
                        st.error(msg)
    st.stop()

# ==============================================================================
# MÀN HÌNH 2: ỨNG DỤNG CHÍNH (ĐÃ ĐĂNG NHẬP)
# ==============================================================================
user = st.session_state.user
user_id = user["id"]

# --- SIDEBAR: THÔNG TIN USER & CÀI ĐẶT VÍ ---
st.sidebar.markdown(f"### 👤 Xin chào, **{user['username']}**")
if st.sidebar.button("🚪 Đăng xuất", use_container_width=True):
    st.session_state.user = None
    st.rerun()

st.sidebar.divider()
st.sidebar.header("⚙️ Cài đặt Ví & Quy tắc")

so_du_ban_dau = st.sidebar.number_input(
    "Số dư ví chính ban đầu (đ):",
    min_value=0, value=int(user["so_du_ban_dau"]), step=500_000, format="%d"
)

cac_moc = [5000, 10000, 20000, 50000]
idx_moc = cac_moc.index(user["moc_lam_tron"]) if user["moc_lam_tron"] in cac_moc else 1
moc_lam_tron = st.sidebar.selectbox(
    "Mốc làm tròn (Round-up):", options=cac_moc, index=idx_moc, format_func=lambda x: f"{x:,.0f} đ"
)

bat_auto_sweep = st.sidebar.toggle("Bật tự động quét tiền nhàn rỗi", value=user["bat_auto_sweep"])
nguong_an_toan = st.sidebar.number_input(
    "Ngưỡng quỹ an toàn (đ):",
    min_value=0, value=int(user["nguong_an_toan"]), step=500_000, format="%d"
)

ds_goi = list(CAU_HINH_GOI.keys())
idx_goi = ds_goi.index(user["goi_dau_tu"]) if user["goi_dau_tu"] in ds_goi else 1
goi_dau_tu = st.sidebar.selectbox("Khẩu vị rủi ro:", ds_goi, index=idx_goi)

if st.sidebar.button("💾 Lưu cài đặt vào Database", use_container_width=True):
    db.update_user_settings(user_id, so_du_ban_dau, moc_lam_tron, nguong_an_toan, bat_auto_sweep, goi_dau_tu)
    user["so_du_ban_dau"] = so_du_ban_dau
    user["moc_lam_tron"] = moc_lam_tron
    user["nguong_an_toan"] = nguong_an_toan
    user["bat_auto_sweep"] = bat_auto_sweep
    user["goi_dau_tu"] = goi_dau_tu
    st.sidebar.success("Đã lưu cài đặt!")

st.sidebar.divider()
so_nam = st.sidebar.slider("Thời gian dự phóng (năm):", min_value=1, max_value=10, value=5)

# --- LẤY DỮ LIỆU TỪ SQLITE ---
rows = db.get_transactions(user_id)
if len(rows) > 0:
    df = pd.DataFrame(rows, columns=["ID", "Ngày", "Nội dung", "Số tiền (đ)"])
    df["Tiền lẻ trích (đ)"] = df["Số tiền (đ)"].apply(lambda x: tinh_tien_le(x, moc_lam_tron))
    tong_chi_tieu = int(df["Số tiền (đ)"].sum())
    tong_tien_le = int(df["Tiền lẻ trích (đ)"].sum())
else:
    df = pd.DataFrame(columns=["ID", "Ngày", "Nội dung", "Số tiền (đ)", "Tiền lẻ trích (đ)"])
    tong_chi_tieu = 0
    tong_tien_le = 0

so_du_sau_chi = so_du_ban_dau - tong_chi_tieu - tong_tien_le
tien_auto_sweep = max(0, so_du_sau_chi - nguong_an_toan) if bat_auto_sweep else 0
so_du_vi_chinh_cuoi = so_du_sau_chi - tien_auto_sweep
tong_von_dau_tu = tong_tien_le + tien_auto_sweep

# --- TIÊU ĐỀ & 3 TABS ---
st.title("💸 Tối ưu Dòng tiền Vi mô vào Ví Đầu tư")

tab1, tab2, tab3 = st.tabs(["📊 Tổng quan (Dashboard)", "➕ Giao dịch & Lịch sử", "📂 Import Sao kê CSV"])

# ------------------------------------------------------------------------------
# TAB 1: DASHBOARD
# ------------------------------------------------------------------------------
with tab1:
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("💳 Ví chính còn lại", f"{so_du_vi_chinh_cuoi:,.0f} đ")
    col2.metric("🪙 Tiền lẻ gom (Round-up)", f"{tong_tien_le:,.0f} đ", delta=f"Mốc {moc_lam_tron:,.0f}đ")
    col3.metric("🤖 Quét dư (Auto-sweep)", f"{tien_auto_sweep:,.0f} đ", delta=f"Giữ {nguong_an_toan:,.0f}đ" if bat_auto_sweep else "Đang tắt")
    col4.metric("🚀 Tổng vốn Ví đầu tư", f"{tong_von_dau_tu:,.0f} đ", delta=goi_dau_tu)

    st.divider()
    chart_col1, chart_col2 = st.columns([1.6, 1])

    with chart_col1:
        st.subheader(f"📈 Dự phóng tăng trưởng tài sản ({so_nam} năm)")
        lai_suat = CAU_HINH_GOI[goi_dau_tu]["lai_suat"]
        cac_nam = list(range(0, so_nam + 1))
        gt_nam_im = [tong_von_dau_tu * ((1 + 0.001) ** n) for n in cac_nam]
        gt_dau_tu = [tong_von_dau_tu * ((1 + lai_suat) ** n) for n in cac_nam]

        fig_line = go.Figure()
        fig_line.add_trace(go.Scatter(x=cac_nam, y=gt_dau_tu, mode="lines+markers", name=f"Đầu tư ({goi_dau_tu})", line=dict(color="#00CC96", width=3)))
        fig_line.add_trace(go.Scatter(x=cac_nam, y=gt_nam_im, mode="lines+markers", name="Ví thanh toán (0.1%/năm)", line=dict(color="#EF553B", width=2, dash="dash")))
        fig_line.update_layout(xaxis_title="Số năm", yaxis_title="Giá trị (VND)", hovermode="x unified", margin=dict(l=20, r=20, t=30, b=20))
        st.plotly_chart(fig_line, use_container_width=True)

    with chart_col2:
        st.subheader("🍰 Phân bổ rổ tài sản tự động")
        phan_bo = CAU_HINH_GOI[goi_dau_tu]["phan_bo"]
        df_pie = pd.DataFrame({"Tài sản": list(phan_bo.keys()), "Tỷ trọng (%)": list(phan_bo.values())})
        fig_pie = px.pie(df_pie, values="Tỷ trọng (%)", names="Tài sản", hole=0.45)
        fig_pie.update_layout(margin=dict(l=20, r=20, t=30, b=20))
        st.plotly_chart(fig_pie, use_container_width=True)

# ------------------------------------------------------------------------------
# TAB 2: GIAO DỊCH & LỊCH SỬ
# ------------------------------------------------------------------------------
with tab2:
    st.subheader("➕ Thêm giao dịch chi tiêu mới")
    with st.form("form_chi_tieu", clear_on_submit=True):
        c1, c2, c3, c4 = st.columns([1.2, 2.5, 1.5, 1])
        with c1:
            ngay_gd = st.date_input("Ngày", value=date.today())
        with c2:
            noi_dung = st.text_input("Nội dung chi tiêu", placeholder="VD: Mua trà sữa, Ăn trưa...")
        with c3:
            so_tien = st.number_input("Số tiền (đ)", min_value=1000, value=35000, step=1000, format="%d")
        with c4:
            st.write("")
            st.write("")
            nut_them = st.form_submit_button("Thêm GD", use_container_width=True)

    if nut_them:
        if noi_dung.strip() == "":
            st.warning("Vui lòng nhập nội dung chi tiêu!")
        else:
            db.add_transaction(user_id, ngay_gd, noi_dung, so_tien)
            st.success(f"Đã lưu **{noi_dung}** ({so_tien:,.0f} đ) vào cơ sở dữ liệu!")
            st.rerun()

    st.divider()
    st.subheader("📋 Lịch sử giao dịch đã lưu")
    if len(df) > 0:
        df_hien_thi = df.copy()
        df_hien_thi["Số tiền (đ)"] = df_hien_thi["Số tiền (đ)"].apply(lambda x: f"{x:,.0f}")
        df_hien_thi["Tiền lẻ trích (đ)"] = df_hien_thi["Tiền lẻ trích (đ)"].apply(lambda x: f"{x:,.0f}")
        st.dataframe(df_hien_thi, width="stretch", hide_index=True)

        # Công cụ xuất báo cáo CSV & Xóa
        col_exp, col_del, col_clear = st.columns([1.2, 1.5, 1])
        with col_exp:
            csv_data = df.to_csv(index=False).encode("utf-8-sig")
            st.download_button("⬇️ Xuất báo cáo CSV", data=csv_data, file_name=f"baocao_{user['username']}.csv", mime="text/csv", use_container_width=True)
        with col_del:
            id_xoa = st.selectbox("Chọn ID cần xóa:", options=df["ID"].tolist())
            if st.button("Xóa giao dịch đã chọn", use_container_width=True):
                db.delete_transaction(int(id_xoa), user_id)
                st.rerun()
        with col_clear:
            st.write("")
            st.write("")
            if st.button("🗑️ Xóa toàn bộ", use_container_width=True):
                db.clear_all_transactions(user_id)
                st.rerun()
    else:
        st.info("Chưa có giao dịch nào. Hãy thêm thủ công ở trên hoặc sang Tab Import Sao kê CSV.")

# ------------------------------------------------------------------------------
# TAB 3: IMPORT SAO KÊ CSV
# ------------------------------------------------------------------------------
with tab3:
    st.subheader("📂 Nhập hàng loạt từ file Sao kê Ngân hàng (CSV)")
    st.write("File CSV cần có đúng 3 cột: **`Ngày`**, **`Nội dung`**, **`Số tiền`**.")

    mau_csv = "Ngày,Nội dung,Số tiền\n2026-12-10,Ăn sáng phở bò,42000\n2026-12-11,Cà phê Highland,35000\n2026-12-12,Siêu thị Winmart,143000\n2026-12-13,Đặt Grab đi học,28000\n"
    st.download_button("⬇️ Tải file CSV mẫu để thử nghiệm", data=mau_csv.encode("utf-8-sig"), file_name="sao_ke_mau.csv", mime="text/csv")

    uploaded_file = st.file_uploader("Chọn file CSV từ máy tính:", type=["csv"])
    if uploaded_file is not None:
        try:
            df_up = pd.read_csv(uploaded_file)
            required_cols = {"Ngày", "Nội dung", "Số tiền"}
            if not required_cols.issubset(set(df_up.columns)):
                st.error(f"File CSV thiếu cột bắt buộc! Cần có: {required_cols}")
            else:
                st.write("Xem trước dữ liệu:")
                st.dataframe(df_up.head(10), width="stretch", hide_index=True)
                if st.button("📥 Nhập toàn bộ giao dịch vào Database"):
                    for _, row in df_up.iterrows():
                        db.add_transaction(user_id, str(row["Ngày"]), str(row["Nội dung"]), int(row["Số tiền"]))
                    st.success(f"Đã import thành công {len(df_up)} giao dịch!")
                    st.rerun()
        except Exception as e:
            st.error(f"Lỗi đọc file: {e}")