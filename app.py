from parameter import get_command
from db import get_data
import tempfile,subprocess,os
from pandasgui import show
import streamlit as st
import traceback


# Streamlit UI
st.set_page_config(page_title="資料查詢小工具", layout="wide")

# 側邊欄
with st.sidebar:
    st.header("📘 使用說明")
    st.markdown("""

- 點擊下方按鈕載入資料
- 資料將會在一個新的 GUI 視窗（PandasGUI）中開啟
- 請確保本程式在桌面環境下執行（非純瀏覽器）

<span style="color:Red">關鍵字: PandasGUI、Data_Load</span>
""", unsafe_allow_html=True)

# 主畫面
st.title("📝 Data Query")

st.markdown("使用 PandasGUI 查看資料庫內容，具備篩選、視覺化、排序等功能。")

# === 點擊按鈕載入資料 ===
if st.button("🔄 載入並開啟 GUI"):
    with st.spinner("📦 資料載入中，請稍候..."):
        NoiseExceed = get_data()
        # 每頁顯示筆數
        page_size = 20
        total_rows = NoiseExceed.shape[0]
        total_pages = (total_rows - 1) // page_size + 1

        # 選擇頁碼
        page = st.number_input("選擇頁碼", min_value=1, max_value=total_pages, step=1)

        # 計算切片位置
        start = (page - 1) * page_size
        end = start + page_size
        st.dataframe(NoiseExceed.iloc[start:end])#.style.highlight_max(axis=0))
    if NoiseExceed.empty:
        st.warning("⚠️ 無法連接資料庫或沒有資料")
    else:
        st.success(f"✅ 資料成功載入，共 **{len(NoiseExceed)}** 筆。請稍候 GUI 開啟...")

        # === 將資料寫入暫存 CSV ===
        with tempfile.NamedTemporaryFile(delete=False, suffix=".csv") as tmp_csv:
            NoiseExceed.to_csv(tmp_csv.name, index=False)
            tmp_csv_path = tmp_csv.name

        # === 建立 GUI 的 Python 代碼字串 ===
        python_code = get_command(tmp_csv_path)

        # 將代碼寫入到臨時文件
        with tempfile.NamedTemporaryFile(delete=False, suffix=".py") as temp_py_file:
            temp_py_file.write(python_code.encode())
            temp_py_path = temp_py_file.name
            print("📍 臨時 Python 檔案路徑：", temp_py_path)
        # 使用 subprocess 執行這段代碼
        try:
            result = subprocess.run(
                ['python', temp_py_path],
                check=True,
                capture_output=True,
                text=True
            )
        except subprocess.CalledProcessError as e:
            st.error("❌ 啟動 PandasGUI 時出錯")
            
            if e.stderr:
                st.subheader("stderr 訊息")
                st.code(e.stderr)
            else:
                st.warning("⚠️ 沒有 stderr 訊息，改顯示 stdout")
                st.code(e.stdout or "（stdout 也為空）")

            # 額外顯示例外詳細堆疊
            st.subheader("🔍 Python traceback（可能來自 subprocess 本身）")
            st.code(traceback.format_exc())
        finally:
            # 清理暫存 CSV 和 Python 文件
            if os.path.exists(tmp_csv_path):
                os.remove(tmp_csv_path)
            if os.path.exists(temp_py_path):
                os.remove(temp_py_path)
else:
    st.info("👆 點擊按鈕以載入並啟動 GUI")