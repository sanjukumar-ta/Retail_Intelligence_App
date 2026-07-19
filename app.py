import streamlit as st
import pandas as pd
import asyncio
import sys

# --- FIX: Silence the Windows asyncio ConnectionResetError spam ---
if sys.platform == 'win32':
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

# Set page config
st.set_page_config(
    page_title="Retail Sales Intelligence Dashboard",
    page_icon="🛍️",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.title("🛍️ Retail Sales Intelligence Dashboard")
st.markdown("A unified intelligence system for weekly retail sales performance, regional distributions, product categories, and store targets.")

# Sidebar Data Ingestion
st.sidebar.header("📁 Data Ingestion")
st.sidebar.markdown("Upload the required operational data sheets below to initialize the dashboard.")

weekly_sales_file = st.sidebar.file_uploader(
    "Upload Weekly Sales (retail_weekly_sales.xlsx)", 
    type=["xlsx"],
    help="Upload the Excel sheet containing transaction details, weekly records, gross and net sales, and stockouts."
)

store_master_file = st.sidebar.file_uploader(
    "Upload Store Master (store_master.xlsx)", 
    type=["xlsx"],
    help="Upload the Excel sheet containing store details, master IDs, regional configurations, and formats."
)

if not weekly_sales_file or not store_master_file:
    st.info("👋 Welcome! Please upload both **'retail_weekly_sales.xlsx'** and **'store_master.xlsx'** Excel sheets in the sidebar to populate the performance dashboards.")
    
    # Showcase required schema structure
    with st.expander("ℹ️ Required File Schemas"):
        col_s, col_m = st.columns(2)
        with col_s:
            st.markdown("**retail_weekly_sales.xlsx** structure:")
            st.code("week_start_date | store_id | net_sales | gross_sales | sales_target | transactions | returns_amount | discount_amount | product_category | stockouts | inventory_on_hand")
        with col_m:
            st.markdown("**store_master.xlsx** structure:")
            st.code("store_id | store_name | region | city | store_format")
else:
    try:
        # Load sheets with openpyxl engine
        df_sales = pd.read_excel(weekly_sales_file, engine="openpyxl")
        df_store = pd.read_excel(store_master_file, engine="openpyxl")
        
        # Validation checks
        if "store_id" not in df_sales.columns:
            st.error("❌ Schema mismatch: The weekly sales file is missing the required **'store_id'** column.")
        elif "store_id" not in df_store.columns:
            st.error("❌ Schema mismatch: The store master file is missing the required **'store_id'** column.")
        else:
            # Prevent duplicate columns (_x, _y) if sales data already has region/city/format
            cols_to_use = df_store.columns.difference(df_sales.columns).tolist()
            cols_to_use.append("store_id")
            
            # Merge sales with master on store_id
            df = pd.merge(df_sales, df_store[cols_to_use], on="store_id", how="left")
            
            # Standardize Dates
            if "week_start_date" in df.columns:
                df["week_start_date"] = pd.to_datetime(df["week_start_date"], errors="coerce").dt.strftime('%Y-%m-%d')
                df["week_start_date"] = df["week_start_date"].fillna("Unknown Date")
                
            # Force Numeric Types (Added stockouts and inventory_on_hand)
            numeric_cols = [
                "net_sales", "sales_target", "transactions", 
                "returns_amount", "discount_amount", "gross_sales",
                "stockouts", "inventory_on_hand"
            ]
            for col in numeric_cols:
                if col in df.columns:
                    df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0.0)
            
            # Interactive cascading filters
            st.sidebar.markdown("---")
            st.sidebar.header("🔍 Interactive Filters")
            
            filtered_df = df.copy()
            
            # Filter 1: Week
            weeks_avail = sorted(filtered_df["week_start_date"].dropna().unique().tolist()) if "week_start_date" in filtered_df.columns else []
            selected_weeks = st.sidebar.multiselect("Week", options=weeks_avail, placeholder="All Weeks")
            if selected_weeks:
                filtered_df = filtered_df[filtered_df["week_start_date"].isin(selected_weeks)]
                
            # Filter 2: Region
            regions_avail = sorted(filtered_df["region"].dropna().unique().tolist()) if "region" in filtered_df.columns else []
            selected_regions = st.sidebar.multiselect("Region", options=regions_avail, placeholder="All Regions")
            if selected_regions:
                filtered_df = filtered_df[filtered_df["region"].isin(selected_regions)]
                
            # Filter 3: store_id
            stores_avail = sorted(filtered_df["store_id"].dropna().unique().tolist()) if "store_id" in filtered_df.columns else []
            selected_stores = st.sidebar.multiselect("Store ID", options=stores_avail, placeholder="All Stores")
            if selected_stores:
                filtered_df = filtered_df[filtered_df["store_id"].isin(selected_stores)]
                
            # Filter 4: City
            cities_avail = sorted(filtered_df["city"].dropna().unique().tolist()) if "city" in filtered_df.columns else []
            selected_cities = st.sidebar.multiselect("City", options=cities_avail, placeholder="All Cities")
            if selected_cities:
                filtered_df = filtered_df[filtered_df["city"].isin(selected_cities)]
                
            # Filter 5: Store Format
            formats_avail = sorted(filtered_df["store_format"].dropna().unique().tolist()) if "store_format" in filtered_df.columns else []
            selected_formats = st.sidebar.multiselect("Store Format", options=formats_avail, placeholder="All Formats")
            if selected_formats:
                filtered_df = filtered_df[filtered_df["store_format"].isin(selected_formats)]
                
            # Filter 6: Product Category
            categories_avail = sorted(filtered_df["product_category"].dropna().unique().tolist()) if "product_category" in filtered_df.columns else []
            selected_categories = st.sidebar.multiselect("Product Category", options=categories_avail, placeholder="All Categories")
            if selected_categories:
                filtered_df = filtered_df[filtered_df["product_category"].isin(selected_categories)]
            
            # --- TOP-LEVEL KPI METRICS ---
            st.markdown("### 📊 Operational & Financial KPIs")
            
            # Safe metrics calculations
            net_sales = float(filtered_df["net_sales"].sum()) if "net_sales" in filtered_df.columns else 0.0
            target = float(filtered_df["sales_target"].sum()) if "sales_target" in filtered_df.columns else 0.0
            transaction_count = float(filtered_df["transactions"].sum()) if "transactions" in filtered_df.columns else 0.0
            return_amount = float(filtered_df["returns_amount"].sum()) if "returns_amount" in filtered_df.columns else 0.0
            discount_amount = float(filtered_df["discount_amount"].sum()) if "discount_amount" in filtered_df.columns else 0.0
            gross_sales = float(filtered_df["gross_sales"].sum()) if "gross_sales" in filtered_df.columns else 0.0
            
            target_achievement = (net_sales / target * 100) if target > 0 else 0.0
            atv = (net_sales / transaction_count) if transaction_count > 0 else 0.0
            return_rate = (return_amount / net_sales * 100) if net_sales > 0 else 0.0
            discount_rate = (discount_amount / gross_sales * 100) if gross_sales > 0 else 0.0
            
            # Render KPIs stacked vertically on individual lines
            st.metric("Net Sales", f"${net_sales:,.2f}")
            st.metric("Target Achievement", f"{target_achievement:.2f}%")
            st.metric("Avg Transaction Value (ATV)", f"${atv:,.2f}")
            st.metric("Return Rate", f"{return_rate:.2f}%")
            st.metric("Discount Rate", f"{discount_rate:.2f}%")
            
            st.markdown("---")
            
            # --- DATA VISUALIZATIONS ---
            # ROW 1: Trend and Region
            viz_col1, viz_col2 = st.columns(2)
            
            with viz_col1:
                st.subheader("📈 Weekly Sales Trend")
                if "week_start_date" in filtered_df.columns and "net_sales" in filtered_df.columns:
                    weekly_trend = filtered_df.groupby("week_start_date")["net_sales"].sum()
                    if not weekly_trend.empty:
                        st.line_chart(weekly_trend, width="stretch")
                    else:
                        st.info("No sales data available for the weekly trend based on current filters.")
                else:
                    st.warning("Trend analysis requires 'week_start_date' and 'net_sales' columns.")
                    
            with viz_col2:
                st.subheader("🗺️ Sales Distribution by Region")
                if "region" in filtered_df.columns and "net_sales" in filtered_df.columns:
                    region_sales = filtered_df.groupby("region")["net_sales"].sum()
                    if not region_sales.empty:
                        st.bar_chart(region_sales, width="stretch")
                    else:
                        st.info("No sales data available by region based on current filters.")
                else:
                    st.warning("Regional analysis requires 'region' and 'net_sales' columns.")
            
            st.markdown("---")
            
            # ROW 2: Category and Leaderboard
            cat_col, lead_col = st.columns([3, 2])
            
            with cat_col:
                st.subheader("📦 Category Performance")
                if "product_category" in filtered_df.columns and "net_sales" in filtered_df.columns:
                    category_sales = filtered_df.groupby("product_category")["net_sales"].sum().sort_values(ascending=False)
                    if not category_sales.empty:
                        st.bar_chart(category_sales, width="stretch")
                    else:
                        st.info("No category sales available based on current filters.")
                else:
                    st.warning("Category analysis requires 'product_category' and 'net_sales' columns.")
                    
            with lead_col:
                st.subheader("🏆 Store Leaderboard")
                if "store_id" in filtered_df.columns and "net_sales" in filtered_df.columns:
                    leaderboard = filtered_df.groupby("store_id")["net_sales"].sum().reset_index()
                    leaderboard = leaderboard.sort_values(by="net_sales", ascending=False)
                    if not leaderboard.empty:
                        st.dataframe(
                            leaderboard.rename(columns={"store_id": "Store ID", "net_sales": "Total Net Sales ($)"}),
                            hide_index=True,
                            width="stretch"
                        )
                    else:
                        st.info("No store data available for the leaderboard.")
                else:
                    st.warning("Leaderboard requires 'store_id' and 'net_sales' columns.")

            st.markdown("---")

            # ROW 3: Stockout Risk
            stockout_col, empty_col = st.columns([3, 2])
            
            with stockout_col:
                st.subheader("⚠️ Stockout Risk (By Store)")
                if "stockouts" in filtered_df.columns and "store_id" in filtered_df.columns:
                    stockout_risk = filtered_df.groupby("store_id")["stockouts"].sum().sort_values(ascending=False)
                    if not stockout_risk.empty and stockout_risk.sum() > 0:
                        st.bar_chart(stockout_risk, width="stretch")
                    else:
                        st.info("No stockouts recorded based on current filters.")
                else:
                    st.warning("Stockout risk analysis requires 'stockouts' and 'store_id' columns.")

                    
            # --- AUTOMATED BUSINESS INSIGHTS ---
            st.markdown("---")
            st.subheader("💡 Business Insights")
            
            if filtered_df.empty:
                st.warning("⚠️ The current filters have excluded all rows. Reset some selections to recalculate automated insights.")
            else:
                # Regional Insights
                if "region" in filtered_df.columns and "net_sales" in filtered_df.columns:
                    region_totals = filtered_df.groupby("region")["net_sales"].sum()
                    if not region_totals.empty:
                        highest_region = region_totals.idxmax()
                        highest_sales = region_totals.max()
                        lowest_region = region_totals.idxmin()
                        lowest_sales = region_totals.min()
                        
                        st.markdown(f"🌟 **Top Performing Region:** **{highest_region}** with total sales of **${highest_sales:,.2f}**.")
                        st.markdown(f"⚠️ **Lowest Performing Region:** **{lowest_region}** with total sales of **${lowest_sales:,.2f}**.")
                
                # Store-level Target Achievement < 100%
                if "store_id" in filtered_df.columns and "net_sales" in filtered_df.columns and "sales_target" in filtered_df.columns:
                    store_perf = filtered_df.groupby("store_id")[["net_sales", "sales_target"]].sum().reset_index()
                    store_perf["Achievement"] = store_perf.apply(
                        lambda r: (r["net_sales"] / r["sales_target"] * 100) if r["sales_target"] > 0 else 0.0, axis=1
                    )
                    
                    underperforming_stores = store_perf[store_perf["Achievement"] < 100.0].sort_values(by="Achievement")
                    
                    if not underperforming_stores.empty:
                        st.markdown("🔴 **Underperforming Stores (Target Achievement < 100%):**")
                        under_text = ", ".join([
                            f"**{r['store_id']}** ({r['Achievement']:.1f}% met)" 
                            for _, r in underperforming_stores.iterrows()
                        ])
                        st.markdown(under_text)
                    else:
                        st.markdown("✅ **Excellent Operational Output:** All filtered stores have fully achieved or exceeded 100% of their respective target quotas.")
            
            # --- DATA EXPORT ---
            st.markdown("---")
            st.subheader("📥 Export Dashboard State")
            csv_data = filtered_df.to_csv(index=False).encode("utf-8")
            st.download_button(
                label="📥 Download Filtered Dataset (CSV)",
                data=csv_data,
                file_name="retail_filtered_intelligence.csv",
                mime="text/csv",
                help="Download the complete operational rows matching the current sidebar active filters."
            )
            
    except Exception as e:
        st.error(f"💥 Failed to load operational spreadsheets: {e}")
        st.info("💡 Make sure your Excel files are not corrupted and have valid sheet layouts.")
