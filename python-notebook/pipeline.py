"""Financial analytics, reproducible from UCI Online Retail and deterministic simulations.
All monetary calculations use GBP pence (integers); dates use a fixed historical reporting close.
"""
from pathlib import Path
import argparse
import hashlib
import json
import os
import urllib.request
import zipfile

import pandas as pd
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
START = pd.Timestamp("2011-01-01")
ASOF = pd.Timestamp("2011-11-30")
SOURCE = "https://archive.ics.uci.edu/static/public/352/online+retail.zip"
SEED = 7426
MONTHS = pd.period_range(START, ASOF, freq="M").astype(str).tolist()
BUCKETS = ["Current", "1–30", "31–60", "61–90", "90+"]

def stable(s):
    return int(hashlib.sha256(str(s).encode()).hexdigest()[:12],16)

def json_rows(df):
    return json.loads(df.to_json(orient='records',date_format='iso',date_unit='s'))

def write_json(path,obj):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(obj,ensure_ascii=False,separators=(',',':'),allow_nan=False))

def fetch_source(work):
    path=work/'Online Retail.xlsx'
    if path.exists(): return path
    z=work/'online-retail.zip'
    urllib.request.urlretrieve(SOURCE,z)
    with zipfile.ZipFile(z) as archive:
        with archive.open('Online Retail.xlsx') as f: path.write_bytes(f.read())
    z.unlink()
    return path

def make_records(source,work):
    raw=pd.read_excel(source, dtype={'InvoiceNo':str,'StockCode':str}, engine='openpyxl')
    raw['source_row']=raw.index+2
    raw['InvoiceDate']=pd.to_datetime(raw.InvoiceDate,errors='coerce')
    issues=[]
    def flag(rule,mask,detail,status='Excluded'):
        ids=raw.loc[mask,'source_row']
        issues.append(dict(rule=rule,count=int(mask.sum()),records=[str(x) for x in ids.iloc[:12]],reason=detail,status=status))
    inperiod=raw.InvoiceDate.ge(START)&raw.InvoiceDate.lt(ASOF+pd.Timedelta(days=1))
    flag('Scope: outside reporting period',~inperiod,'Only complete calendar months January–November 2011 are included.')
    good=inperiod.copy()
    for rule,mask,description in [
        ('Missing customer',raw.CustomerID.isna(),'Customer cannot be joined to a customer account.'),
        ('Missing product/invoice/date',raw.StockCode.isna()|raw.InvoiceNo.isna()|raw.InvoiceDate.isna(),'Required key or date absent.'),
        ('Non-merchandise SKU',~raw.StockCode.fillna('').str.fullmatch(r'[0-9]{5}[A-Za-z]?'),'Postage, manual adjustments and special codes are outside product-margin scope.'),
        ('Zero quantity or nonpositive price',raw.Quantity.eq(0)|raw.UnitPrice.le(0)|raw.Quantity.isna()|raw.UnitPrice.isna(),'No measurable positive unit price or quantity.')]:
        m=good&mask; flag(rule,m,description); good &= ~mask
    duplicate=raw.duplicated(subset=['InvoiceNo','StockCode','Description','Quantity','InvoiceDate','UnitPrice','CustomerID','Country'],keep='first')
    flag('Identical transaction rows',good&duplicate,'Identical source records treated conservatively as duplicates; could include legitimate repeated lines.')
    good &= ~duplicate
    returns=good&raw.Quantity.lt(0)
    flag('Negative quantity / return',returns,'Return lines retained as signed sales and COGS reversals.','Retained')
    x=raw.loc[good].copy()
    x['customer_id']=x.CustomerID.astype('int64').map(lambda n: f'C{stable(n)%100000000:08d}')
    x['region']=np.where(x.Country.eq('United Kingdom'),'UK','International')
    x['order_id']=x.InvoiceNo
    x['product_id']=x.StockCode
    x['order_date']=x.InvoiceDate.dt.normalize()
    x['month']=x.order_date.dt.to_period('M').astype(str)
    x['unit_price_pence']=(x.UnitPrice*100).round().astype('int64')
    x['quantity']=x.Quantity.astype('int64')
    x['revenue_pence']=x.quantity*x.unit_price_pence
    x['discount_pence']=0
    x['line_id']=x.source_row
    # Stable, per-product illustrative cost, bounded by median selling price.
    products=x.loc[x.quantity.gt(0)].groupby('product_id',as_index=False).agg(median_price=('unit_price_pence','median'),product_name=('Description','first'))
    products.product_name=products.product_name.fillna('Unknown product').str.strip()
    products['unit_cost_pence']=[max(1,round(price*(0.43+(stable(pid)%46)/100))) for pid,price in zip(products.product_id,products.median_price)]
    # Exclude returns-only product codes from this model only; financial reconciliation documents them.
    mm=~x.product_id.isin(products.product_id)
    issues.append(dict(rule='Product with no observed positive-price sale',count=int(mm.sum()),records=x.loc[mm,'line_id'].head(12).astype(str).tolist(),reason='Cost reference cannot be established; excluded from aligned sales and margin scope.',status='Excluded'))
    x=x.loc[~mm].copy()
    x=x.merge(products[['product_id','unit_cost_pence']],on='product_id',how='left',validate='many_to_one')
    x['cogs_pence']=x.quantity*x.unit_cost_pence
    x['gross_profit_pence']=x.revenue_pence-x.cogs_pence
    orders=x[['line_id','order_id','customer_id','order_date','month','product_id','quantity','unit_price_pence','discount_pence','region','revenue_pence','cogs_pence','gross_profit_pence']]
    customers=x[['customer_id']].drop_duplicates().sort_values('customer_id')
    product_table=products[['product_id','product_name','unit_cost_pence']]
    # Simulated credit ledger: invoices only on positive sale orders, with payer/region group to maintain unique grain.
    pos=x.loc[x.quantity.gt(0)]
    inv=pos.groupby(['order_id','customer_id','region'],as_index=False).agg(invoice_date=('order_date','min'),invoice_amount_pence=('revenue_pence','sum'))
    inv['invoice_id']=['SIM-'+str(o)+'-'+c+'-'+r[0] for o,c,r in zip(inv.order_id,inv.customer_id,inv.region)]
    inv['due_date']=inv.invoice_date+pd.to_timedelta(30,unit='D')
    pay=[]
    for row in inv.itertuples(index=False):
        h=stable(row.invoice_id+str(SEED)); amount=int(row.invoice_amount_pence)
        # deterministic customer propensity plus invoice-level variability
        risk=stable(row.customer_id)%100
        if risk<14 and h%100<67: 
            parts=[(max(1,(amount*35)//100),20+h%35)] if amount>1 else []
        elif h%100<27:
            first=max(1,(amount*55)//100)
            parts=[(first,12+h%35),(amount-first,40+h%85)]
        else:
            lag=10+h%20 if risk<65 else 30+h%75
            parts=[(amount,lag)]
        for i,(value,lag) in enumerate(parts,1):
            if value>0: pay.append((row.invoice_id+f'-P{i}',row.invoice_id,row.invoice_date+pd.Timedelta(days=int(lag)),int(value)))
    payments=pd.DataFrame(pay,columns=['payment_id','invoice_id','payment_date','payment_amount_pence'])
    inv=inv[['invoice_id','customer_id','order_id','region','invoice_date','due_date','invoice_amount_pence']]
    included=payments[payments.payment_date.le(ASOF)]
    grouped=included.groupby('invoice_id').agg(paid_pence=('payment_amount_pence','sum'),last_payment_date=('payment_date','max'))
    ar=inv.merge(grouped,left_on='invoice_id',right_index=True,how='left',validate='one_to_one')
    ar['paid_pence']=ar.paid_pence.fillna(0).astype('int64')
    ar['outstanding_pence']=ar.invoice_amount_pence-ar.paid_pence
    ar['days_overdue']=np.where(ar.outstanding_pence.gt(0),np.maximum((ASOF-ar.due_date).dt.days,0),0).astype('int64')
    ar['aging']=pd.cut(ar.days_overdue,[-1,0,30,60,90,np.inf],labels=BUCKETS).astype(str)
    ar['status']=np.where(ar.outstanding_pence.eq(0),'Paid',np.where(ar.days_overdue.gt(0),'Overdue','Current'))
    ar['historical_delay_days']=np.where(ar.outstanding_pence.eq(0),np.maximum((ar.last_payment_date-ar.due_date).dt.days.fillna(0),0),np.nan)
    # Opening + monthly snapshots. Simulate stock from monthly and prior-month observed positive units plus deterministic buffers.
    demand=pos.groupby(['product_id','month']).quantity.sum()
    inv_snap=[]
    for p in product_table.itertuples(index=False):
        h=stable(p.product_id)
        for j,period in enumerate(['2010-12']+MONTHS):
            this=int(demand.get((p.product_id,period),0))
            prior=int(demand.get((p.product_id, str(pd.Period(period,freq='M')-1)),0))
            base=max(1,round((this+prior)/2))
            units=max(0,int(base*(0.10+(h%160)/100))+int(h%17))
            if h%19==0: units+=int(base*3)+10
            if h%31==0: units=0
            date=pd.Period(period,freq='M').end_time.normalize()
            inv_snap.append((p.product_id,date,period,units,this,p.unit_cost_pence,units*p.unit_cost_pence))
    inventory=pd.DataFrame(inv_snap,columns=['product_id','snapshot_date','month','stock_quantity','monthly_sales_quantity','unit_cost_pence','inventory_value_pence'])
    # Verified source & model checks. Credit notes deliberately not simulated; returns stay in net sales.
    assert orders.line_id.is_unique and product_table.product_id.is_unique and inv.invoice_id.is_unique and payments.payment_id.is_unique
    assert payments.invoice_id.isin(inv.invoice_id).all() and orders.product_id.isin(product_table.product_id).all()
    assert ar.outstanding_pence.ge(0).all()
    assert (ar.invoice_amount_pence==ar.paid_pence+ar.outstanding_pence).all()
    assert inventory.stock_quantity.ge(0).all()
    checks=[
        {'name':'Unique source line, product, invoice and payment identifiers','status':'PASS','value':int(len(orders))},
        {'name':'Payment and product foreign keys','status':'PASS','value':int(len(payments))},
        {'name':'Invoice amount = paid as-of + outstanding','status':'PASS','value':int((ar.invoice_amount_pence-ar.paid_pence-ar.outstanding_pence).abs().sum())},
        {'name':'Nonnegative outstanding and inventory quantity','status':'PASS','value':0},
        {'name':'One aging category per unpaid invoice','status':'PASS','value':int(ar.outstanding_pence.gt(0).sum())}
    ]
    # Isolated deterministic test records: confirm each rule detects an intentionally invalid case.
    test_i=pd.DataFrame([('TEST-OVER-001',100,ASOF),('TEST-DUE-001',500,pd.NaT)],columns=['invoice_id','amount','due'])
    test_p=pd.DataFrame([('TEST-DUP-001','TEST-OVER-001',120),('TEST-DUP-001','TEST-DUE-001',10),('TEST-ORPHAN-001','MISSING',50)],columns=['payment_id','invoice_id','amount'])
    test_s=pd.DataFrame([('TEST-STOCK-001',-1,ASOF)],columns=['product_id','stock','date'])
    detections=[
        (test_p.loc[test_p.payment_id.duplicated(keep=False),'payment_id'].unique().tolist(),'Duplicate payment ID','Two rows with same payment ID','Potential inflated allocation'),
        (test_p.loc[~test_p.invoice_id.isin(test_i.invoice_id),'payment_id'].tolist(),'Orphan payment','Invoice absent','Cannot allocate'),
        (test_i.loc[test_i.due.isna(),'invoice_id'].tolist(),'Missing due date','Blank due_date','Cannot age balance'),
        (test_i.loc[test_i.invoice_id.map(test_p.groupby('invoice_id').amount.sum()).fillna(0)>test_i.amount,'invoice_id'].tolist(),'Overallocated invoice','Payment > invoice amount','Negative residual requires review'),
        (test_s.loc[test_s.stock.lt(0)|test_s.date.isna(),'product_id'].tolist(),'Invalid inventory snapshot','-1 units','Invalid snapshot')]
    assert all(len(ids)==1 for ids,_,_,_ in detections)
    fixtures=[{'record_id':rid,'rule':rule,'observed':value,'reason':reason,'status':'Simulated test detected; quarantined'} for ids,rule,value,reason in detections for rid in ids]
    checks.append({'name':'Invalid financial test fixtures detected','status':'PASS','value':len(fixtures)})
    for name,table in [('customers',customers),('products',product_table),('orders',orders),('invoices',inv),('payments',payments),('inventory',inventory),('receivables',ar)]:
        table.to_csv(work/f'{name}.csv',index=False)
    return raw,orders,customers,product_table,inv,payments,ar,inventory,issues,checks,fixtures

def summarise(raw,orders,customers,products,inv,payments,ar,inventory,issues,checks,fixtures,source):
    sales=orders.groupby(['month','region'],as_index=False).agg(revenue=('revenue_pence','sum'),cogs=('cogs_pence','sum'),profit=('gross_profit_pence','sum'),orders=('order_id','nunique'),positive_units=('quantity',lambda v:v[v>0].sum()))
    # Valid order count: positive merchandise lines, not cancellations/return-only transactions.
    n=orders[orders.quantity.gt(0)].groupby(['month','region']).order_id.nunique()
    sales['orders']=[int(n.get((m,r),0)) for m,r in zip(sales.month,sales.region)]
    prod=orders.groupby(['month','region','product_id'],as_index=False).agg(revenue=('revenue_pence','sum'),profit=('gross_profit_pence','sum'),units=('quantity','sum'))
    cust=orders.groupby(['month','region','customer_id'],as_index=False).agg(revenue=('revenue_pence','sum'))
    paid=payments[payments.payment_date.le(ASOF)].merge(inv[['invoice_id','region']],on='invoice_id',validate='many_to_one')
    paid['month']=paid.payment_date.dt.to_period('M').astype(str)
    payment_trend=paid.groupby(['month','region'],as_index=False).payment_amount_pence.sum()
    # Inventory turnover and DIO period-level evidence. Scope is global; inventory is not attributed to region.
    stock_monthly=inventory.groupby('month',as_index=False).agg(value=('inventory_value_pence','sum'),units=('stock_quantity','sum'))
    final=inventory[inventory.month.eq(MONTHS[-1])].copy()
    prior_demand=orders[orders.quantity.gt(0)&orders.month.isin(MONTHS[-3:])].groupby('product_id').quantity.sum()
    final['last_3_month_sales']=[int(prior_demand.get(x,0)) for x in final.product_id]
    final['cover_days']=np.where(final.last_3_month_sales.gt(0),final.stock_quantity/(final.last_3_month_sales/91),np.nan)
    final['slow']=((final.stock_quantity.gt(0))&(final.last_3_month_sales.eq(0)|final.cover_days.gt(90)))
    final['stockout_signal']=final.stock_quantity.eq(0)&final.last_3_month_sales.gt(0)
    sums=orders[['revenue_pence','cogs_pence','gross_profit_pence']].sum()
    credit=int(inv.invoice_amount_pence.sum())
    outstanding=int(ar.outstanding_pence.sum())
    overdue=int(ar.loc[ar.days_overdue.gt(0),'outstanding_pence'].sum())
    days=(ASOF-START).days+1
    cogs=int(sums.cogs_pence)
    avg_inv=float(stock_monthly.value.mean())
    total_order_count=orders.loc[orders.quantity.gt(0),'order_id'].nunique()
    headline=dict(revenue=int(sums.revenue_pence),cogs=cogs,profit=int(sums.gross_profit_pence),orders=int(total_order_count),
        billed=credit,paid=int(ar.paid_pence.sum()),outstanding=outstanding,overdue=overdue,
        closing_dso=outstanding/credit*days if credit else None,inventory_value=int(final.inventory_value_pence.sum()),
        inventory_units=int(final.stock_quantity.sum()),avg_inventory=round(avg_inv),turnover=cogs/avg_inv if avg_inv>0 else None,
        dio=avg_inv/cogs*days if cogs>0 else None,slow_value=int(final.loc[final.slow,'inventory_value_pence'].sum()),
        stockout_count=int(final.stockout_signal.sum()),margin_improvement=round(int(sums.revenue_pence)*0.01),inventory_scenario=round(int(final.inventory_value_pence.sum())*.1))
    # Monthly margin changes as investigation indicators, not fraud findings.
    m=sales.groupby('month',as_index=False)[['revenue','profit']].sum()
    m['margin']=m.profit/m.revenue
    for row in m.assign(change=m.margin.diff()).dropna().itertuples(index=False):
        if abs(row.change)>=.03:
            issues.append(dict(rule='Gross margin change ≥3 percentage points',count=1,records=[row.month],reason=f'Margin changed {row.change*100:+.2f} pp; review simulated cost and product mix.',status='Review'))
    # Late-payment behaviour only fully settled invoices, separately from aging.
    ar_detail=ar[['invoice_id','customer_id','region','invoice_date','due_date','invoice_amount_pence','paid_pence','outstanding_pence','days_overdue','aging','status','historical_delay_days']].copy()
    ar_detail['invoice_date']=ar_detail.invoice_date.dt.strftime('%Y-%m-%d')
    ar_detail['due_date']=ar_detail.due_date.dt.strftime('%Y-%m-%d')
    return {'meta':{'asOf':str(ASOF.date()),'start':str(START.date()),'months':MONTHS,'source':'UCI Online Retail, Chen (2015), CC BY 4.0','sourceUrl':'https://doi.org/10.24432/C5BW33','sourceSha256':hashlib.sha256(source.read_bytes()).hexdigest(),'rawRows':len(raw),'validLines':len(orders),'products':len(products),'customers':len(customers),'currency':'GBP','sqlVerification':'Not run'},'headline':headline,'sales':json_rows(sales),'productNames':dict(zip(products.product_id,products.product_name)),'products':json_rows(prod),'customers':json_rows(cust),'invoices':json_rows(ar_detail),'payments':json_rows(payment_trend),'stockMonths':json_rows(stock_monthly),'inventory':json_rows(final[['product_id','stock_quantity','last_3_month_sales','inventory_value_pence','cover_days','slow','stockout_signal']]),'issues':issues,'checks':checks,'fixtures':fixtures,'agingBuckets':BUCKETS}

def verify_mysql(work, expected):
    """Compare the Python totals to the same calculation in MySQL."""

    import mysql.connector

    tables = {
        "customers": ["customer_id"],
        "products": ["product_id", "product_name", "unit_cost_pence"],
        "orders": [
            "line_id", "order_id", "customer_id", "order_date", "product_id",
            "quantity", "unit_price_pence", "discount_pence", "region",
        ],
        "invoices": [
            "invoice_id", "customer_id", "order_id", "region", "invoice_date",
            "due_date", "invoice_amount_pence",
        ],
        "payments": ["payment_id", "invoice_id", "payment_date", "payment_amount_pence"],
        "inventory": [
            "product_id", "snapshot_date", "stock_quantity", "monthly_sales_quantity",
        ],
    }

    with mysql.connector.connect(
        host=os.getenv("MYSQL_HOST", "127.0.0.1"),
        port=int(os.getenv("MYSQL_PORT", "3306")),
        user=os.environ["MYSQL_USER"],
        password=os.environ["MYSQL_PASSWORD"],
    ) as connection:
        with connection.cursor() as cursor:
            execute_sql_file(cursor, "schema.sql")

            # Check every table before writing any data.
            for name in tables:
                cursor.execute(f"SELECT COUNT(*) FROM {name.upper()}")
                if cursor.fetchone()[0]:
                    raise RuntimeError(f"{name.upper()} is populated. Use a fresh project schema.")

            for name, columns in tables.items():
                load_mysql_table(cursor, work, name, columns)
            connection.commit()

            execute_sql_file(cursor, "analytics.sql")
            compare_totals(cursor, expected)
            execute_sql_file(cursor, "analysis_queries.sql")


def execute_sql_file(cursor, filename):
    sql = (ROOT / "sql" / filename).read_text()
    for statement in sql.split(";"):
        if statement.strip():
            cursor.execute(statement)
            if cursor.with_rows:
                cursor.fetchall()


def load_mysql_table(cursor, work, name, columns):
    rows = pd.read_csv(
        work / f"{name}.csv",
        dtype={"product_id": str, "order_id": str},
    )[columns]
    column_names = ", ".join(column.upper() for column in columns)
    placeholders = ", ".join(["%s"] * len(columns))
    insert_sql = f"INSERT INTO {name.upper()} ({column_names}) VALUES ({placeholders})"

    for offset in range(0, len(rows), 5_000):
        batch = rows.iloc[offset:offset + 5_000]
        cursor.executemany(insert_sql, list(batch.itertuples(index=False, name=None)))


def compare_totals(cursor, expected):
    cursor.execute("""
        SELECT
            SUM(REVENUE_PENCE),
            SUM(COGS_PENCE),
            SUM(GROSS_PROFIT_PENCE)
        FROM V_SALES
    """)
    sales_totals = [int(value) for value in cursor.fetchone()]
    assert sales_totals == [expected["revenue"], expected["cogs"], expected["profit"]]

    cursor.execute("""
        SELECT
            SUM(INVOICE_AMOUNT_PENCE),
            SUM(PAID_PENCE),
            SUM(OUTSTANDING_PENCE),
            SUM(CASE WHEN DAYS_OVERDUE > 0 THEN OUTSTANDING_PENCE ELSE 0 END)
        FROM V_RECEIVABLES
    """)
    receivable_totals = [int(value) for value in cursor.fetchone()]
    assert receivable_totals == [
        expected["billed"], expected["paid"], expected["outstanding"], expected["overdue"],
    ]

    cursor.execute("""
        SELECT SUM(INVENTORY_VALUE_PENCE), SUM(STOCK_QUANTITY)
        FROM V_INVENTORY
        WHERE SNAPSHOT_DATE = '2011-11-30'
    """)
    stock_totals = [int(value) for value in cursor.fetchone()]
    assert stock_totals == [expected["inventory_value"], expected["inventory_units"]]


def run(source, work, mysql=False):
    work.mkdir(parents=True, exist_ok=True)
    tables = make_records(source, work)
    snapshot = summarise(*tables, source)

    if mysql:
        verify_mysql(work, snapshot["headline"])
        snapshot["meta"]["sqlVerification"] = (
            "PASS: independent MySQL 8 vs Python revenue, COGS, gross profit, "
            "receivables and closing stock"
        )
        snapshot["checks"].append({
            "name": "MySQL vs Python financial totals",
            "status": "PASS",
            "value": 0,
        })

    write_json(ROOT / "dashboard" / "public" / "data" / "analysis.json", snapshot)
    summary_keys = ["meta", "headline", "issues", "checks", "fixtures", "sales", "stockMonths"]
    write_json(work / "summary.json", {key: snapshot[key] for key in summary_keys})
    print(json.dumps(snapshot["headline"], indent=2))
    return snapshot


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path)
    parser.add_argument("--work", type=Path, default=ROOT / "work")
    parser.add_argument("--mysql", action="store_true")
    args = parser.parse_args()

    args.work.mkdir(parents=True, exist_ok=True)
    run(args.source or fetch_source(args.work), args.work, args.mysql)
