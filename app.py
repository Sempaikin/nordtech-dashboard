
import streamlit as st
import pandas as pd
import plotly.express as px

# Dashboard iestatījumi
st.set_page_config(page_title="NordTech Analītika", layout="wide")
st.title("📊 NordTech Biznesa Stratēģiskais Pārskats")

# --- DATU IELĀDE ---
@st.cache_data
def load_data():
    df = pd.read_csv("data/cleaned_orders.csv")
    tk = pd.read_csv("data/cleaned_tickets.csv")
    # Tipu sakārtošana sasaistei
    df['Transaction_ID'] = df['Transaction_ID'].astype(str).str.strip()
    df['Date'] = pd.to_datetime(df['Date'])
    if 'Linked_Order_ID' in tk.columns:
        tk['Linked_Order_ID'] = tk['Linked_Order_ID'].dropna().astype(float).astype(int).astype(str).str.strip()
    return df, tk

df, tk = load_data()

# --- SIDEBAR: FILTRI ---
st.sidebar.header("Filtri")
all_cats = sorted(df['Product_Category'].unique())
cat_filter = st.sidebar.multiselect("Produktu kategorija", all_cats, default=all_cats)

min_date, max_date = df['Date'].min().date(), df['Date'].max().date()
date_range = st.sidebar.date_input("Laika periods", [min_date, max_date])

# Filtrēšana
mask = df['Product_Category'].isin(cat_filter)
if isinstance(date_range, list) and len(date_range) == 2:
    mask = mask & (df['Date'].dt.date >= date_range[0]) & (df['Date'].dt.date <= date_range[1])
filtered_df = df[mask]

# --- KPI RINDA ---
c1, c2, c3 = st.columns(3)
total_rev = filtered_df['Revenue'].sum()
ref_sum = filtered_df['Refund_Amount'].sum()
ref_pct = (filtered_df['Is_Returned'].sum() / len(filtered_df) * 100) if len(filtered_df) > 0 else 0
c1.metric("Kopējie Ieņēmumi", f"€{total_rev:,.2f}")
c2.metric("Atgriezumu % (un summa)", f"{ref_pct:.1f}% (€{ref_sum:,.2f})")
#c2.metric("Atgriezumu īpatsvars", f"{ref_pct:.1f}%")
c3.metric("Klientu pieteikumi", len(tk))

# --- VIZUĀĻI: 1. RINDA (Tendences un TOP Sūdzības) ---
col1, col2 = st.columns(2)

with col1:
    daily_rev = filtered_df.groupby('Date')['Revenue'].sum().reset_index()
    fig1 = px.line(daily_rev, x='Date', y='Revenue', title="Pārdošanas dinamika")
    st.plotly_chart(fig1, use_container_width=True)

with col2:
    # NLP: TOP 5 Sūdzību iemesli (PIE Chart)
    if 'Kategorija' in tk.columns:
        # English: Extracting top 5 issues for better visualization
        top_issues = tk['Kategorija'].value_counts().nlargest(5).reset_index()
        top_issues.columns = ['Iemesls', 'Skaits']
        
        fig2 = px.pie(top_issues, values='Skaits', names='Iemesls', 
                      title="TOP 5 Sūdzību iemesli (NLP analīze)",
                      hole=0.4, color_discrete_sequence=px.colors.sequential.RdBu)
        st.plotly_chart(fig2, use_container_width=True)

# --- VIZUĀĻI: 2. RINDA (Kategorijas un Korelācija) ---
col3, col4 = st.columns(2)

with col3:
    # Atgriezumi pa kategorijām
    cat_ret = df.groupby('Product_Category')['Is_Returned'].mean().reset_index()
    cat_ret['Is_Returned'] *= 100
    fig3 = px.bar(cat_ret.sort_values('Is_Returned'), x='Is_Returned', y='Product_Category', 
                  orientation='h', title="Atgriešanas % pa kategorijām",
                  labels={'Is_Returned': 'Atgriešanas %'}, color='Is_Returned')
    st.plotly_chart(fig3, use_container_width=True)

with col4:
    # Cenas korelācija
    df['Cenu_grupa'] = pd.cut(df['Price'], bins=[0, 100, 500, 1000, 10000], 
                              labels=['<100€', '100-500€', '500-1000€', '1000+€'])
    price_analysis = df.groupby('Cenu_grupa')['Is_Returned'].mean().reset_index()
    price_analysis['Is_Returned'] *= 100
    fig4 = px.bar(price_analysis, x='Cenu_grupa', y='Is_Returned', 
                  title="Cenas ietekme uz atgriešanas varbūtību",
                  labels={'Is_Returned': 'Atgriešanas %'})
    st.plotly_chart(fig4, use_container_width=True)

# --- TABULA: TOP PROBLEM CASES ---
st.subheader("⚠️ Kritiskie gadījumi un klientu atsauksmes")
if 'Linked_Order_ID' in tk.columns:
    problems = pd.merge(filtered_df[filtered_df['Is_Returned']], tk, 
                        left_on='Transaction_ID', right_on='Linked_Order_ID', how='left')
    st.dataframe(
        problems.sort_values('Refund_Amount', ascending=False)[['Transaction_ID', 'Product_Name', 'Refund_Amount', 'Clean_Message']].head(10),
        column_config={"Clean_Message": "Klienta sūdzība", "Refund_Amount": "Summa (€)"},
        use_container_width=True, hide_index=True
    )
