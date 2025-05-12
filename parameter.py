def get_command(tmp_csv_path):
    python_code = f"""
from pandasgui import show
import pandas as pd

# === Step 1：載入與欄位清理 ===
df = pd.read_csv(r'{tmp_csv_path}')

# 轉換時間欄位為 datetime 格式
df['measurementdatetime'] = pd.to_datetime(df['measurementdatetime'])

# 拆解時間欄位
df['date'] = df['measurementdatetime'].dt.date
df['hour'] = df['measurementdatetime'].dt.hour
df['year_month'] = df['measurementdatetime'].dt.to_period('M')

# 修正欄位名稱拼寫 + 嚴謹轉型
df['temperature'] = pd.to_numeric(df.get('tempture', pd.Series(dtype='float64')), errors='coerce')
df['windspeed'] = pd.to_numeric(df.get('windspeed', pd.Series(dtype='float64')), errors='coerce')
df['dba'] = pd.to_numeric(df.get('dba', pd.Series(dtype='float64')), errors='coerce')
df['lmax'] = pd.to_numeric(df.get('lmax', pd.Series(dtype='float64')), errors='coerce')


# === Step 2：處理缺失值（以中位數或平均值補值）===
df['temperature'].fillna(df['temperature'].median(), inplace=True)
df['windspeed'].fillna(df['windspeed'].median(), inplace=True)
df['dba'].fillna(df['dba'].mean(), inplace=True)
df['lmax'].fillna(df['lmax'].mean(), inplace=True)

# === Step 3：衍生欄位與計算邏輯 ===

# 超標幅度：lmax - dba
df['exceed_dba'] = df['lmax'] - df['dba']

# 依時間排序，計算區域內超標持續秒數
df = df.sort_values(by=['areaid','measurementdatetime',  'areaname'])
df['exceed_duration'] = df.groupby('areaname')['measurementdatetime'].diff().dt.total_seconds()

print(df.dtypes)
# === Step 4：統計分析用表格 ===

# 每日各區平均溫度與風速
df_temp = df.groupby(['date', 'areaname', 'areaid'])['temperature'].mean().reset_index()
df_wind = df.groupby(['date', 'areaname', 'areaid'])['windspeed'].mean().reset_index()

# 區域整體平均風速
df_avgwind = df_wind.groupby(['areaname', 'areaid'])['windspeed'].mean().reset_index()

# 每日件數統計
df_count = df.groupby(['date', 'areaname', 'areaid']).size().reset_index(name='count')

# 每日噪音平均與超標幅度
df_wave = df.groupby(['date', 'areaname', 'areaid'])[['dba', 'exceed_dba']].mean().reset_index()

# 每日超標次數
df_exceed_count = df[df['dba'] > 90].groupby(['date', 'areaname', 'areaid']).size().reset_index(name='exceed_count')

# 各區最大風速與最大噪音
df_max_wind = df.groupby(['areaname', 'areaid'])['windspeed'].max().reset_index(name='max_windspeed')
df_max_dba = df.groupby(['areaname', 'areaid'])['dba'].max().reset_index(name='max_dba')
df_max_lmax = df.groupby(['areaname', 'areaid'])['lmax'].max().reset_index(name='max_lmax')

# 各區平均溫度與風速
df_area_avg_temp = df.groupby(['areaname', 'areaid'])['temperature'].mean().reset_index(name='avg_temperature')
df_area_avg_wind = df.groupby(['areaname', 'areaid'])['windspeed'].mean().reset_index(name='avg_windspeed')

# 每日超標總件數（全區加總）
df_daily_exceed_count = df[df['dba'] > 90].groupby('date').size().reset_index(name='daily_exceed_count')

# 每日各區超標次數
df_daily_area_exceed_count = df[df['dba'] > 90].groupby(['date', 'areaname', 'areaid']).size().reset_index(name='daily_area_exceed_count')

# 溫度與噪音每日平均值（後續可算相關性）
df_temp_dba_correlation = df.groupby(['date', 'areaname', 'areaid'])[['temperature', 'dba']].mean().reset_index()

# 噪音與 lmax 標準差
df_dba_std = df.groupby(['areaname', 'areaid'])['dba'].std().reset_index(name='dba_std')
df_lmax_std = df.groupby(['areaname', 'areaid'])['lmax'].std().reset_index(name='lmax_std')

# 每區噪音與風速之相關係數
df_corr = df.dropna(subset=['dba', 'windspeed']).groupby(['areaname', 'areaid']).apply(lambda x: x[['dba', 'windspeed']].corr().iloc[0, 1]).reset_index(name='dba_windspeed_corr')

# 每日每小時超標件數
df_hourly_exceed = df[df['dba'] > 90].groupby(['areaname', 'areaid', 'hour']).size().reset_index(name='hourly_exceed_count')

# 每月平均噪音
df_monthly_avg_dba = df.groupby('year_month')['dba'].mean().reset_index(name='monthly_avg_dba')

# 各區噪音總超標持續時間（秒）
df_exceed_duration = df[df['dba'] > 90].groupby(['areaname', 'areaid'])['exceed_duration'].sum().reset_index(name='total_exceed_duration')

# 每日各區超標比率（超標次數 / 總件數）
df_day_total = df.groupby(['date', 'areaname', 'areaid']).size().reset_index(name='total_count')
df_exceed = df[df['dba'] > 90].groupby(['date', 'areaname', 'areaid']).size().reset_index(name='exceed_count')
df_exceed_ratio = pd.merge(df_day_total, df_exceed, on=['date', 'areaname', 'areaid'], how='left')
df_exceed_ratio['exceed_count'].fillna(0, inplace=True)
df_exceed_ratio['exceed_ratio'] = df_exceed_ratio['exceed_count'] / df_exceed_ratio['total_count']

# 每日每小時平均 dBA（分析噪音熱時段）
df_hourly_avg_dba = df.groupby(['date', 'hour', 'areaname', 'areaid'])['dba'].mean().reset_index(name='hourly_avg_dba')

# 綜合合併
df_summary_date = df_temp \
    .merge(df_wind, on=['date', 'areaname', 'areaid'], how='outer') \
    .merge(df_wave, on=['date', 'areaname', 'areaid'], how='outer') \
    .merge(df_count, on=['date', 'areaname', 'areaid'], how='outer') \
    .merge(df_exceed_count, on=['date', 'areaname', 'areaid'], how='outer').sort_values(by=['areaid', 'date', 'areaname'])

df_summary_area = df_area_avg_temp \
.merge(df_area_avg_wind, on=['areaname', 'areaid'], how='outer') \
.merge(df_max_dba, on=['areaname', 'areaid'], how='outer') \
.merge(df_max_lmax, on=['areaname', 'areaid'], how='outer') \
.merge(df_max_wind, on=['areaname', 'areaid'], how='outer') \
.merge(df_dba_std, on=['areaname', 'areaid'], how='outer') \
.merge(df_lmax_std, on=['areaname', 'areaid'], how='outer') \
.merge(df_exceed_duration, on=['areaname', 'areaid'], how='outer')\
.merge(df_corr, on=['areaname', 'areaid'], how='outer').sort_values(by=['areaid','areaname'])
numeric_df = df.select_dtypes(include='number')
# === Step 5：開啟 GUI 檢視分析結果 ===
show(
    df=numeric_df,
    df_temp=df_temp,
    df_wind=df_wind,
    df_avgwind=df_avgwind,
    df_count=df_count,
    df_wave=df_wave,
    df_exceed_count=df_exceed_count,
    df_max_wind=df_max_wind,
    df_max_dba=df_max_dba,
    df_max_lmax=df_max_lmax,
    df_area_avg_temp=df_area_avg_temp,
    df_area_avg_wind=df_area_avg_wind,
    df_daily_exceed_count=df_daily_exceed_count,
    df_daily_area_exceed_count=df_daily_area_exceed_count,
    df_temp_dba_correlation=df_temp_dba_correlation,
    df_dba_std=df_dba_std,
    df_lmax_std=df_lmax_std,
    df_corr=df_corr,
    df_hourly_exceed=df_hourly_exceed,
    df_monthly_avg_dba=df_monthly_avg_dba,
    df_exceed_duration=df_exceed_duration,
    df_exceed_ratio=df_exceed_ratio,
    df_hourly_avg_dba=df_hourly_avg_dba,
    df_summary_date=df_summary_date,
    df_summary_area=df_summary_area
)
"""
    return python_code
