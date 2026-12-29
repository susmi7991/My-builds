import sqlite3
from datetime import date
import pandas as pd
import streamlit as st
import numpy as np

DB_PATH = 'expenses.db'
EXPENSE_CATEGORIES = ['Food', 'Travel', 'Bills', 'Shopping', 'Health', 'Other']
INCOME_CATEGORIES = ['Salary', 'Freelance', 'Investments', 'Other']
PLAN_CATEGORIES = ['Deduction', 'Expenses', 'Lifestyle', 'Festive', 'Savings', 'Liquid Savings']
DEFAULT_EVENTS = {
    'Deduction': ['EMI'],
    'Expenses': ['Room Rent', 'Give at Home', 'Term Insurance', 'Health Insurance', 'Office Expense', 'My Own Expense'],
    'Lifestyle': ['HDFC Credit', 'ICICI Credit'],
    'Festive': ['Udhari'],
    'Savings': ['RD1', 'RD2', 'RD3', 'RD4'],
    'Liquid Savings': ['FD/Save'],
}

st.set_page_config(page_title='MY Financial Planner & Tracker', page_icon='💰', layout='wide', initial_sidebar_state='expanded')
st.markdown('''<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Outfit:wght@500;600;700;800&display=swap');
/* Streamlit's theme variables provide consistent surfaces in both modes. */
.stApp {font-family:'DM Sans',sans-serif;background:var(--background-color);color:var(--text-color);}
h1,h2,h3 {font-family:'Outfit',sans-serif !important;letter-spacing:-.025em;color:var(--text-color) !important;}
[data-testid="stSidebar"] {background:var(--secondary-background-color);border-right:1px solid color-mix(in srgb,var(--text-color) 13%,transparent);}
[data-testid="stSidebar"] * {color:var(--text-color);}
[data-testid="stSidebar"] [role="radiogroup"] label {padding:9px 12px;border-radius:12px;margin:3px 0;}
[data-testid="stSidebar"] [role="radiogroup"] label:hover {background:color-mix(in srgb,var(--primary-color) 14%,transparent);}
[data-testid="stMetric"] {background:var(--secondary-background-color);border:1px solid color-mix(in srgb,var(--text-color) 12%,transparent);border-radius:18px;padding:20px 18px;box-shadow:0 8px 25px rgba(0,0,0,.045);}
[data-testid="stMetricLabel"] {color:var(--text-color);opacity:.8;}
[data-testid="stMetricValue"] {color:var(--text-color);font-family:'Outfit',sans-serif;font-weight:700;}
.stButton>button[kind="primary"],.stFormSubmitButton>button[kind="primary"] {background:#6366f1;border:0;color:#fff;border-radius:11px;}
.stButton>button,.stDownloadButton>button,.stFormSubmitButton>button {border-radius:11px;font-weight:600;}
[data-testid="stDataFrame"],[data-testid="stForm"] {border-radius:16px;overflow:hidden;}
.hero {padding:25px 30px;border-radius:22px;background:linear-gradient(115deg,#293d83,#6257c9 68%,#7c71e4);color:#fff;margin-bottom:22px;box-shadow:0 12px 35px rgba(40,62,129,.15);}
.hero h2 {color:#fff !important;margin:0;font-size:1.85rem;}
.hero p {margin:8px 0 0;color:#f0f0ff;}
.eyebrow {text-transform:uppercase;letter-spacing:2px;font-size:.75rem;font-weight:700;color:#d4d8ff;margin-bottom:6px;}
@media(prefers-color-scheme:dark){.hero {background:linear-gradient(115deg,#172554,#3730a3 68%,#4338ca);box-shadow:0 12px 35px rgba(0,0,0,.25);}}
@media(max-width:640px){.hero{padding:20px}.hero h2{font-size:1.4rem}}
</style>''', unsafe_allow_html=True)

@st.cache_resource
def get_conn():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False, timeout=30)
    conn.execute('PRAGMA journal_mode=WAL')
    conn.executescript('''
    CREATE TABLE IF NOT EXISTS transactions (id INTEGER PRIMARY KEY AUTOINCREMENT, tx_date TEXT NOT NULL, tx_type TEXT NOT NULL CHECK(tx_type IN ('expense','income')), category TEXT NOT NULL, amount REAL NOT NULL CHECK(amount > 0), note TEXT);
    CREATE TABLE IF NOT EXISTS budgets (category TEXT NOT NULL, month_key TEXT NOT NULL, limit_amount REAL NOT NULL CHECK(limit_amount >= 0), PRIMARY KEY(category,month_key));
    CREATE TABLE IF NOT EXISTS monthly_plans (id INTEGER PRIMARY KEY AUTOINCREMENT, month_key TEXT NOT NULL, plan_category TEXT NOT NULL, event_name TEXT NOT NULL, estimated_cost REAL NOT NULL DEFAULT 0, actual_amount REAL NOT NULL DEFAULT 0);
    CREATE TABLE IF NOT EXISTS monthly_income (month_key TEXT PRIMARY KEY, income_amount REAL NOT NULL DEFAULT 0);
    ''')
    conn.commit()
    return conn

conn = get_conn()
def query(sql, params=()): return pd.read_sql_query(sql, conn, params=params)
def execute(sql, params=()):
    with conn: conn.execute(sql, params)
def money(v): return f'₹{float(v):,.2f}'
def hero(kicker, title, subtitle):
    st.markdown(f'<div class="hero"><div class="eyebrow">{kicker}</div><h2>{title}</h2><p>{subtitle}</p></div>', unsafe_allow_html=True)
def load_plans(month): return query('SELECT id, plan_category, event_name, estimated_cost, actual_amount FROM monthly_plans WHERE month_key=? ORDER BY id', (month,))
def load_transactions():
    df=query('SELECT id,tx_date,tx_type,category,amount,note FROM transactions ORDER BY tx_date DESC,id DESC')
    if not df.empty:
        df['tx_date']=pd.to_datetime(df['tx_date']);df['month_key']=df['tx_date'].dt.strftime('%Y-%m')
    return df

with st.sidebar:
    st.markdown('## 💰 My Money')
    st.caption('YOUR PERSONAL FINANCE SPACE')
    page=st.radio('Navigation',['📊 Financial Dashboard','📅 Monthly Planner','📈 Annual Overview','💳 Expense Tracker'])
    st.divider()
    today=date.today()
    years=list(range(2026,2036))
    year=st.selectbox('Financial Year',years,index=years.index(today.year) if today.year in years else 0)
    month_names=['January','February','March','April','May','June','July','August','September','October','November','December']
    month_name=st.selectbox('Month',month_names,index=today.month-1)
    st.divider()
    st.caption('✨ Plan smart. Spend mindfully. Save consistently.')
month_key=f'{year}-{month_names.index(month_name)+1:02d}'
plans=load_plans(month_key)
row=conn.execute('SELECT income_amount FROM monthly_income WHERE month_key=?',(month_key,)).fetchone()
monthly_income=float(row[0]) if row else 130000.0
estimated=float(plans.estimated_cost.sum()) if not plans.empty else 0.0
actual=float(plans.actual_amount.sum()) if not plans.empty else 0.0
balance=monthly_income-actual

if page=='📊 Financial Dashboard':
    hero('Your money at a glance',f'{month_name} {year} Overview','A clear picture of your income, commitments and available funds.')
    a,b,c,d=st.columns(4)
    a.metric('💵 Monthly Income',money(monthly_income));b.metric('🎯 Planned Allocation',money(estimated));c.metric('✅ Actual Allocation',money(actual));d.metric('💎 Available Balance',money(balance))
    if balance<0: st.error(f'Allocations exceed income by {money(-balance)}.')
    elif actual>0: st.success(f'You have {money(balance)} remaining this month.')
    if plans.empty: st.info('No plan yet. Create one in Monthly Planner.')
    else:
        summary=plans.groupby('plan_category')[['estimated_cost','actual_amount']].sum().reindex(PLAN_CATEGORIES,fill_value=0).reset_index()
        summary['Difference']=summary.estimated_cost-summary.actual_amount
        summary['Income Allocation %']=summary.estimated_cost/monthly_income*100 if monthly_income>0 else 0.0
        st.subheader('📋 Category-wise Allocation')
        st.dataframe(summary,hide_index=True,use_container_width=True,column_config={'plan_category':'Category','estimated_cost':st.column_config.NumberColumn('Estimated',format='₹%.2f'),'actual_amount':st.column_config.NumberColumn('Given',format='₹%.2f'),'Difference':st.column_config.NumberColumn('Difference',format='₹%.2f'),'Income Allocation %':st.column_config.NumberColumn('Income Allocation %',format='%.1f%%')})
        st.subheader('📊 Estimated vs Actual')
        st.bar_chart(summary.set_index('plan_category')[['estimated_cost','actual_amount']],color=['#6366f1','#14b8a6'])
        st.subheader('🎯 Allocation Progress')
        for _,r in summary.iterrows():
            e=float(r.estimated_cost);a=float(r.actual_amount)
            st.write(f'**{r.plan_category}**  ·  {money(a)} given / {money(e)} planned')
            if e>0: st.progress(min(a/e,1.0))
            elif a>0: st.warning('Actual allocation has no estimate.')

elif page=='📅 Monthly Planner':
    hero('Build your monthly plan',f'{month_name} {year} Planner','Set targets, record actual allocations and track the difference.')
    with st.form('income_form'):
        income_input=st.number_input('💵 Monthly Income (₹)',min_value=0.0,value=monthly_income,step=1000.0)
        if st.form_submit_button('Save Monthly Income',type='primary'):
            execute('INSERT INTO monthly_income VALUES (?,?) ON CONFLICT(month_key) DO UPDATE SET income_amount=excluded.income_amount',(month_key,income_input));st.rerun()
    st.divider()
    if plans.empty:
        st.info('No plan exists for this month.')
        if st.button('✨ Create Default Financial Plan',type='primary'):
            with conn:
                for cat,events in DEFAULT_EVENTS.items():
                    for event in events: conn.execute('INSERT INTO monthly_plans(month_key,plan_category,event_name,estimated_cost,actual_amount) VALUES (?,?,?,0,0)',(month_key,cat,event))
            st.rerun()
    else:
        st.subheader('✏️ Edit Financial Plan')
        editable=plans[['id','plan_category','event_name','estimated_cost','actual_amount']].copy()
        edited=st.data_editor(editable,key=f'editor_{month_key}',hide_index=True,use_container_width=True,num_rows='fixed',disabled=['id'],column_config={'id':None,'plan_category':st.column_config.SelectboxColumn('Plan',options=PLAN_CATEGORIES,required=True),'event_name':st.column_config.TextColumn('Event',required=True),'estimated_cost':st.column_config.NumberColumn('Estimated Cost',min_value=0.0,format='%.2f'),'actual_amount':st.column_config.NumberColumn('Given',min_value=0.0,format='%.2f')})
        if st.button('💾 Save Changes',type='primary'):
            try:
                updates=[]
                for _,r in edited.iterrows():
                    cat=str(r.plan_category).strip();event=str(r.event_name).strip();est=float(r.estimated_cost);act=float(r.actual_amount)
                    if cat not in PLAN_CATEGORIES or not event or not all(pd.notna(x) for x in (est,act)) or min(est,act)<0: raise ValueError('Enter a valid category, event and non-negative amounts.')
                    updates.append((cat,event,est,act,int(r.id)))
                with conn: conn.executemany('UPDATE monthly_plans SET plan_category=?,event_name=?,estimated_cost=?,actual_amount=? WHERE id=?',updates)
                st.rerun()
            except (ValueError,TypeError) as exc: st.error(f'Unable to save: {exc}')
        st.subheader('📌 Monthly Summary')
        a,b,c,d=st.columns(4)
        a.metric('Income',money(monthly_income));b.metric('Estimated',money(estimated));c.metric('Given',money(actual));d.metric('Balance',money(balance))
        st.caption('Summary reflects saved values. Save edits to refresh.')
        breakdown=plans[['plan_category','event_name','estimated_cost','actual_amount']].copy()
        breakdown['Difference']=breakdown.estimated_cost-breakdown.actual_amount
        with st.expander('🔎 Detailed Plan Breakdown',expanded=True): st.dataframe(breakdown,hide_index=True,use_container_width=True)
    st.divider()
    left,right=st.columns([3,2])
    with left:
        st.subheader('➕ Add Financial Event')
        with st.form('add_event',clear_on_submit=True):
            cat=st.selectbox('Plan Category',PLAN_CATEGORIES);event=st.text_input('Event Name')
            est=st.number_input('Estimated Cost',min_value=0.0,step=100.0);act=st.number_input('Given Amount',min_value=0.0,step=100.0)
            if st.form_submit_button('Add Event',type='primary'):
                if not event.strip(): st.error('Please enter an event name.')
                else:
                    execute('INSERT INTO monthly_plans(month_key,plan_category,event_name,estimated_cost,actual_amount) VALUES (?,?,?,?,?)',(month_key,cat,event.strip(),est,act));st.rerun()
    with right:
        if not plans.empty:
            st.subheader('🗑️ Manage Events')
            options={int(r.id):f'{r.plan_category} | {r.event_name} | ID {int(r.id)}' for _,r in plans.iterrows()}
            selected=st.selectbox('Select Event to Delete',list(options),format_func=lambda x:options[x])
            if st.button('Delete Event'):
                execute('DELETE FROM monthly_plans WHERE id=?',(selected,));st.rerun()
            st.download_button('⬇️ Download Monthly Plan',plans.drop(columns=['id']).to_csv(index=False).encode('utf-8-sig'),file_name=f'financial_plan_{month_key}.csv',mime='text/csv')

elif page=='📈 Annual Overview':
    hero('The bigger picture',f'{year} Annual Overview','Compare monthly income, planned allocations and actual spending.')
    totals=query('SELECT month_key,SUM(estimated_cost) estimated,SUM(actual_amount) actual FROM monthly_plans WHERE month_key LIKE ? GROUP BY month_key',(f'{year}-%',))
    incomes=query('SELECT month_key,income_amount FROM monthly_income WHERE month_key LIKE ?',(f'{year}-%',))
    annual=pd.DataFrame({'month_key':[f'{year}-{m:02d}' for m in range(1,13)]}).merge(totals,on='month_key',how='left').merge(incomes,on='month_key',how='left').fillna(0)
    annual['balance']=annual.income_amount-annual.actual
    annual['month']=month_names
    a,b,c,d=st.columns(4)
    a.metric('Annual Income',money(annual.income_amount.sum()));b.metric('Annual Planned',money(annual.estimated.sum()));c.metric('Annual Actual',money(annual.actual.sum()));d.metric('Annual Balance',money(annual.balance.sum()))
    st.caption('Only explicitly saved monthly income is included; unsaved months count as ₹0.')
    st.subheader('📋 Monthly Comparison')
    st.dataframe(annual[['month','income_amount','estimated','actual','balance']],hide_index=True,use_container_width=True)
    st.subheader('📈 Monthly Financial Trend')
    st.line_chart(annual.set_index('month')[['income_amount','estimated','actual']],color=['#6366f1','#f59e0b','#14b8a6'])
    st.download_button('⬇️ Download Annual Summary',annual.to_csv(index=False).encode('utf-8-sig'),file_name=f'annual_financial_summary_{year}.csv',mime='text/csv')

else:
    hero('Know where it goes','Expense Tracker','Record every transaction and stay ahead of category budgets.')
    df=load_transactions()
    months=sorted(set((df.month_key.unique().tolist() if not df.empty else [])+[month_key]),reverse=True)
    selected_month=st.selectbox('Transaction Month',['All']+months,index=months.index(month_key)+1)
    with st.sidebar:
        st.divider();st.subheader('➕ Add Transaction')
        # Type selector lives outside the form so income/expense categories refresh immediately.
        tx_type=st.selectbox('Type',['expense','income'])
        with st.form('transaction_form',clear_on_submit=True):
            tx_date=st.date_input('Date',value=date.today())
            cat=st.selectbox('Category',EXPENSE_CATEGORIES if tx_type=='expense' else INCOME_CATEGORIES)
            amount=st.number_input('Amount',min_value=0.01,step=10.0,format='%.2f');note=st.text_input('Note')
            if st.form_submit_button('Save Transaction',type='primary'):
                execute('INSERT INTO transactions(tx_date,tx_type,category,amount,note) VALUES (?,?,?,?,?)',(str(tx_date),tx_type,cat,float(amount),note.strip()));st.rerun()
        st.divider();st.subheader('🎯 Monthly Budgets')
        budget_month=st.selectbox('Budget Month',months)
        with st.form('budget_form'):
            budget_cat=st.selectbox('Expense Category',EXPENSE_CATEGORIES)
            budget_limit=st.number_input('Monthly Limit',min_value=0.0,step=50.0)
            x,y=st.columns(2);save=x.form_submit_button('Set Limit');remove=y.form_submit_button('Remove')
            if save:
                execute('INSERT INTO budgets VALUES (?,?,?) ON CONFLICT(category,month_key) DO UPDATE SET limit_amount=excluded.limit_amount',(budget_cat,budget_month,budget_limit));st.rerun()
            if remove:
                execute('DELETE FROM budgets WHERE category=? AND month_key=?',(budget_cat,budget_month));st.rerun()
    view=df if df.empty or selected_month=='All' else df[df.month_key==selected_month]
    income=float(view.loc[view.tx_type=='income','amount'].sum()) if not view.empty else 0
    expense=float(view.loc[view.tx_type=='expense','amount'].sum()) if not view.empty else 0
    a,b,c=st.columns(3);a.metric('💵 Income',money(income));b.metric('💳 Expenses',money(expense));c.metric('💎 Net Balance',money(income-expense))
    active=month_key if selected_month=='All' else selected_month
    budgets=query('SELECT category,limit_amount FROM budgets WHERE month_key=?',(active,))
    exp_month=df[(df.month_key==active)&(df.tx_type=='expense')] if not df.empty else pd.DataFrame()
    spent=exp_month.groupby('category').amount.sum().to_dict() if not exp_month.empty else {}
    limits=dict(zip(budgets.category,budgets.limit_amount))
    st.subheader(f'🎯 Category Budgets · {active}')
    if not (set(spent)|set(limits)): st.info('No budgets or expenses for this month.')
    for cat in sorted(set(spent)|set(limits)):
        used=float(spent.get(cat,0));limit=limits.get(cat)
        if not limit: st.write(f'**{cat}:** {money(used)} spent · No budget set');continue
        ratio=used/limit;st.write(f'**{cat}:** {money(used)} / {money(limit)}');st.progress(min(ratio,1.0))
        if ratio>=1: st.error(f'{cat}: Budget reached or exceeded.')
        elif ratio>=.8: st.warning(f'{cat}: Approaching budget limit.')
    st.divider()
    exp_df=view[view.tx_type=='expense'] if not view.empty else pd.DataFrame()
    left,right=st.columns(2)
    with left:
        st.subheader('📊 Expenses by Category')
        if not exp_df.empty: st.bar_chart(exp_df.groupby('category').amount.sum().sort_values(ascending=False),color='#6366f1')
        else: st.caption('No expenses in this period.')
    with right:
        st.subheader('📈 Daily Spend')
        if not exp_df.empty: st.line_chart(exp_df.groupby(exp_df.tx_date.dt.date).amount.sum(),color='#14b8a6')
        else: st.caption('No expenses in this period.')
    st.subheader('🧾 Transactions')
    if view.empty: st.info('No transactions found.')
    else:
        display=view.drop(columns=['month_key']).copy();display['tx_date']=display.tx_date.dt.strftime('%Y-%m-%d')
        st.dataframe(display,hide_index=True,use_container_width=True)
        x,y=st.columns([2,1])
        with x:
            tx_id=st.selectbox('Delete Transaction by ID',[None]+view.id.tolist())
            if tx_id is not None and st.button('Delete Selected Transaction'):
                execute('DELETE FROM transactions WHERE id=?',(int(tx_id),));st.rerun()
        with y: st.download_button('⬇️ Export Transactions CSV',display.to_csv(index=False).encode('utf-8-sig'),file_name='expenses.csv',mime='text/csv')




############ Run this in powershell
##### python -m streamlit run new_app.py
