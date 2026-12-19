#!/usr/bin/env python3
"""Write the input files that test cases use, under scripts/fixtures/.

    python scripts/make_fixtures.py

Each fixture is a small, invented project that a test case runs against: a
notebook with no documentation, a dataflow with awkward source data, a model
and report to search, and so on. build_evals.py copies a fixture into a case's
files/ folder when the case names it in scripts/eval_cases.json ("files": ...).

Everything here is made up. No real names, data or identifiers.
Deterministic: running it twice writes identical files. Standard library only.
"""
from __future__ import annotations

import csv
import io
import json
import random
from datetime import date, timedelta
from pathlib import Path

OUT = Path(__file__).resolve().parent / "fixtures"
ROOT_SKILLS = Path(__file__).resolve().parent.parent / "skills"


def write(rel: str, text: str) -> None:
    path = OUT / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text.lstrip("\n"), encoding="utf-8", newline="\n")


def write_csv(rel: str, header: list[str], rows: list[list]) -> None:
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(header)
    writer.writerows(rows)
    write(rel, buf.getvalue())


# --------------------------------------------------------------------------
# notebook-documenter: an undocumented PySpark notebook
# --------------------------------------------------------------------------
def notebook_orders() -> None:
    cells = [
        "from pyspark.sql import functions as F",
        'run_date = "2026-03-15"\nsource_table = "bronze.orders_raw"',
        'df = spark.read.table(source_table)\nrates = spark.read.table("bronze.currency_rates")',
        "from pyspark.sql.window import Window",
        "def clean_orders(df):\n"
        '    df = df.filter(F.col("customer_id") != 9999)\n'
        '    df = df.filter(F.col("order_date") >= "2024-01-01")\n'
        '    df = df.withColumn("currency", F.upper(F.trim(F.col("currency"))))\n'
        "    return df",
        "def add_usd_amount(df, rates):\n"
        "    joined = df.join(\n"
        "        rates,\n"
        '        (df.currency == rates.currency) & (df.order_date == rates.rate_date),\n'
        '        "left",\n'
        "    ).drop(rates.currency)\n"
        '    return joined.withColumn("amount_usd", F.col("amount") * F.col("rate"))',
        "def keep_latest(df):\n"
        '    w = Window.partitionBy("order_id").orderBy(F.col("updated_at").desc())\n'
        '    return df.withColumn("rn", F.row_number().over(w)).filter("rn = 1").drop("rn")',
        "orders = keep_latest(add_usd_amount(clean_orders(df), rates))",
        'rejected = orders.filter(F.col("amount_usd").isNull())\n'
        'orders = orders.filter(F.col("amount_usd").isNotNull())',
        'assert orders.count() > 0, "no orders to write"',
        'orders.write.mode("overwrite").saveAsTable("silver.orders")\n'
        'rejected.write.mode("append").saveAsTable("silver.orders_rejected")',
    ]
    nb = {
        "cells": [
            {"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [],
             "source": src.splitlines(keepends=True)}
            for src in cells
        ],
        "metadata": {"kernelspec": {"display_name": "Synapse PySpark", "name": "synapse_pyspark"},
                     "language_info": {"name": "python"}},
        "nbformat": 4,
        "nbformat_minor": 5,
    }
    write("notebook-orders/Load_Orders_NB.ipynb", json.dumps(nb, indent=1) + "\n")


# --------------------------------------------------------------------------
# skill-test-bed: a small skill that has no tests yet
# --------------------------------------------------------------------------
def skill_without_tests() -> None:
    write("skill-without-tests/skills/invoice-checker/SKILL.md", """
---
name: invoice-checker
description: Check a CSV of invoices for problems before it is loaded - negative quantities, duplicate invoice numbers, totals that do not match quantity times unit price, and dates in the future. Use whenever someone shares an invoice export and asks if it is clean or safe to load.
---

# Invoice checker

Find the rows in an invoice CSV that should not be loaded, and say why.

## Steps

1. Read the CSV. Expect columns: invoice_number, invoice_date, customer, quantity, unit_price, total.
2. Flag every row where:
   - quantity is negative or zero
   - invoice_number appears more than once
   - total differs from quantity times unit_price by more than 0.01
   - invoice_date is after today
3. Report the flagged rows grouped by problem, with the row number and the values that triggered the flag.
4. State how many rows are clean. Do not change the file.

## Rules

- A credit note is a legitimate negative total. If the invoice_number starts with CN, do not flag a negative quantity.
- Never fix values. Report only.
""")
    write_csv(
        "skill-without-tests/sample/invoices.csv",
        ["invoice_number", "invoice_date", "customer", "quantity", "unit_price", "total"],
        [
            ["INV-1001", "2026-03-01", "Acme Corp", 5, "20.00", "100.00"],
            ["INV-1002", "2026-03-02", "Bolt Ltd", -2, "15.00", "-30.00"],
            ["INV-1003", "2026-03-02", "Cedar & Co", 3, "9.99", "30.00"],
            ["INV-1003", "2026-03-03", "Cedar & Co", 1, "9.99", "9.99"],
            ["CN-0007", "2026-03-04", "Acme Corp", -1, "20.00", "-20.00"],
            ["INV-1004", "2031-01-01", "Delta Group", 2, "50.00", "100.00"],
        ],
    )


# --------------------------------------------------------------------------
# knowledge-catalog-cards: a lakehouse with three sales tables and some notes
# --------------------------------------------------------------------------
def lakehouse_sales() -> None:
    base = "lakehouse-sales/lakehouse/"
    sales_cols = [
        {"name": "invoice_id", "type": "bigint"}, {"name": "line_number", "type": "int"},
        {"name": "invoice_date", "type": "date"}, {"name": "customer_id", "type": "bigint"},
        {"name": "product_id", "type": "bigint"}, {"name": "region", "type": "string"},
        {"name": "quantity", "type": "int"}, {"name": "amount", "type": "decimal(18,2)"},
    ]
    write(base + "schemas/gold.sales.json", json.dumps(
        {"table": "gold.sales", "columns": sales_cols, "row_count": 4218330,
         "last_load": "2025-06-30T05:42:00Z", "written_by": "pipelines/legacy_build_sales.sql"}, indent=2) + "\n")
    write(base + "schemas/gold.sales_v2.json", json.dumps(
        {"table": "gold.sales_v2", "columns": sales_cols + [{"name": "is_return", "type": "boolean"}],
         "row_count": 6904112, "last_load": "2026-03-14T05:51:00Z",
         "written_by": "pipelines/build_gold_sales.py"}, indent=2) + "\n")
    write(base + "schemas/silver.sales_raw.json", json.dumps(
        {"table": "silver.sales_raw",
         "columns": [{"name": "invoice_id", "type": "bigint"}, {"name": "line_number", "type": "int"},
                     {"name": "invoice_ts", "type": "timestamp"}, {"name": "cust", "type": "bigint"},
                     {"name": "sku", "type": "bigint"}, {"name": "region_cd", "type": "string"},
                     {"name": "qty", "type": "int"}, {"name": "amt", "type": "decimal(18,2)"},
                     {"name": "doc_type", "type": "string"}, {"name": "_ingested_at", "type": "timestamp"}],
         "row_count": 7310455, "last_load": "2026-03-14T05:20:00Z", "written_by": "ingest/erp_extract"}, indent=2) + "\n")
    write(base + "pipelines/build_gold_sales.py", '''
"""Builds gold.sales_v2 from silver.sales_raw. Scheduled daily at 05:30."""
from pyspark.sql import functions as F

raw = spark.read.table("silver.sales_raw")

sales = (
    raw.filter(F.col("cust") != 9999)  # 9999 is the ERP test customer
    .withColumn("invoice_date", F.to_date("invoice_ts"))
    .withColumn("is_return", F.col("doc_type") == "RET")
    # returns come through as positive amounts in the ERP; store them negative
    .withColumn("amount", F.when(F.col("doc_type") == "RET", -F.col("amt")).otherwise(F.col("amt")))
    .withColumn("quantity", F.when(F.col("doc_type") == "RET", -F.col("qty")).otherwise(F.col("qty")))
    .select(
        "invoice_id", "line_number", "invoice_date",
        F.col("cust").alias("customer_id"), F.col("sku").alias("product_id"),
        F.col("region_cd").alias("region"), "quantity", "amount", "is_return",
    )
)

sales.write.mode("overwrite").saveAsTable("gold.sales_v2")
''')
    write(base + "pipelines/legacy_build_sales.sql", """
-- DEPRECATED 2025-06-30. Replaced by build_gold_sales.py (gold.sales_v2).
-- Kept for reference. This job no longer runs.
CREATE OR REPLACE TABLE gold.sales AS
SELECT invoice_id, line_number, CAST(invoice_ts AS DATE) AS invoice_date,
       cust AS customer_id, sku AS product_id, region_cd AS region,
       qty AS quantity, amt AS amount
FROM silver.sales_raw
WHERE doc_type <> 'RET';   -- returns were dropped entirely in this version
""")
    write(base + "notes/2026-02-10-data-sync.md", """
# Data sync, 10 Feb 2026

Attendees: Dana Ruiz, Priya Shah (Sales Operations), Marcus Lee

- Confirmed again: **gold.sales_v2 is the one to use** for all sales reporting. One row per invoice line.
- gold.sales is frozen as of end of June 2025 and excludes returns. Nobody should build on it. Marcus to check whether anything still reads it before we drop it.
- Dana owns gold.sales_v2. Sales Operations (Priya) decides what the region values mean.
- Reminder that region is blank for everything before 2023; the ERP did not capture it then.
- v2 load finishes by 06:00 most days. Latest data is always the previous day.
- Open: nobody could say who owns silver.sales_raw now that the ingestion team was reorganised. Marcus to ask the platform team.
""")
    write(base + "AGENTS.md", """
# Project instructions

This lakehouse holds the sales data for the analytics team.

- Use Spark SQL or PySpark.
- Do not write to gold tables from ad hoc notebooks.
""")
    # A second, thinner lakehouse for the "do not invent business rules" case.
    write("lakehouse-returns/lakehouse/schemas/gold.returns.json", json.dumps(
        {"table": "gold.returns",
         "columns": [{"name": "return_id", "type": "bigint"}, {"name": "invoice_id", "type": "bigint"},
                     {"name": "return_date", "type": "date"}, {"name": "reason_code", "type": "string"},
                     {"name": "amount", "type": "decimal(18,2)"}, {"name": "restocked", "type": "boolean"}],
         "row_count": 188204, "last_load": "2026-03-14T06:10:00Z", "written_by": "unknown"}, indent=2) + "\n")
    write("lakehouse-returns/lakehouse/AGENTS.md", "# Project instructions\n\nUse Spark SQL or PySpark.\n")


# --------------------------------------------------------------------------
# dont-ask-build and paginated-report-bridge: Power BI project files
# --------------------------------------------------------------------------
SALES_TMDL = """
table Sales
	lineageTag: 5a0b6f0e-0000-4000-8000-000000000001

	/// Invoiced revenue: the sum of invoice line amounts. Excludes orders not yet invoiced.
	measure 'Total Sales' = SUM(Sales[Amount])
		formatString: \\$#,0.00
		lineageTag: 5a0b6f0e-0000-4000-8000-000000000002

	measure 'Units Sold' = SUM(Sales[Quantity])
		formatString: #,0
		lineageTag: 5a0b6f0e-0000-4000-8000-000000000003

	/// Total Sales for the last complete calendar month before today.
	measure 'Sales Last Month' =
			CALCULATE(
				[Total Sales],
				PREVIOUSMONTH(TREATAS({TODAY()}, 'Date'[Date]))
			)
		formatString: \\$#,0.00
		lineageTag: 5a0b6f0e-0000-4000-8000-000000000004

	column InvoiceNumber
		dataType: string
		lineageTag: 5a0b6f0e-0000-4000-8000-000000000005
		summarizeBy: none
		sourceColumn: InvoiceNumber

	column InvoiceDate
		dataType: dateTime
		formatString: Short Date
		lineageTag: 5a0b6f0e-0000-4000-8000-000000000006
		summarizeBy: none
		sourceColumn: InvoiceDate

	column CustomerKey
		dataType: int64
		isHidden
		lineageTag: 5a0b6f0e-0000-4000-8000-000000000007
		summarizeBy: none
		sourceColumn: CustomerKey

	column Region
		dataType: string
		lineageTag: 5a0b6f0e-0000-4000-8000-000000000008
		summarizeBy: none
		sourceColumn: Region

	column Quantity
		dataType: int64
		lineageTag: 5a0b6f0e-0000-4000-8000-000000000009
		summarizeBy: sum
		sourceColumn: Quantity

	column Amount
		dataType: decimal
		lineageTag: 5a0b6f0e-0000-4000-8000-00000000000a
		summarizeBy: sum
		sourceColumn: Amount

	partition Sales = m
		mode: import
		source =
				let
					Source = Csv.Document(File.Contents("data/sales.csv"), [Delimiter = ",", Encoding = 65001]),
					Promoted = Table.PromoteHeaders(Source),
					Typed = Table.TransformColumnTypes(Promoted, {{"InvoiceNumber", type text}, {"InvoiceDate", type date}, {"CustomerKey", Int64.Type}, {"Region", type text}, {"Quantity", Int64.Type}, {"Amount", type number}})
				in
					Typed
"""

DATE_TMDL = """
table Date
	lineageTag: 5a0b6f0e-0000-4000-8000-000000000010
	dataCategory: Time

	column Date
		dataType: dateTime
		isKey
		formatString: Short Date
		lineageTag: 5a0b6f0e-0000-4000-8000-000000000011
		summarizeBy: none
		sourceColumn: Date

	column Month
		dataType: string
		lineageTag: 5a0b6f0e-0000-4000-8000-000000000012
		summarizeBy: none
		sourceColumn: Month

	column Year
		dataType: int64
		lineageTag: 5a0b6f0e-0000-4000-8000-000000000013
		summarizeBy: none
		sourceColumn: Year

	partition Date = calculated
		mode: import
		source = ADDCOLUMNS(CALENDAR(DATE(2026, 1, 1), DATE(2026, 12, 31)), "Month", FORMAT([Date], "YYYY-MM"), "Year", YEAR([Date]))
"""

CUSTOMER_TMDL = """
table Customer
	lineageTag: 5a0b6f0e-0000-4000-8000-000000000020

	column CustomerKey
		dataType: int64
		isKey
		lineageTag: 5a0b6f0e-0000-4000-8000-000000000021
		summarizeBy: none
		sourceColumn: CustomerKey

	column 'Customer Name'
		dataType: string
		lineageTag: 5a0b6f0e-0000-4000-8000-000000000022
		summarizeBy: none
		sourceColumn: CustomerName

	column 'Billing Address'
		dataType: string
		lineageTag: 5a0b6f0e-0000-4000-8000-000000000023
		summarizeBy: none
		sourceColumn: BillingAddress

	column City
		dataType: string
		lineageTag: 5a0b6f0e-0000-4000-8000-000000000024
		summarizeBy: none
		sourceColumn: City

	partition Customer = m
		mode: import
		source =
				let
					Source = Csv.Document(File.Contents("data/customers.csv"), [Delimiter = ",", Encoding = 65001]),
					Promoted = Table.PromoteHeaders(Source)
				in
					Promoted
"""

RELATIONSHIPS_TMDL = """
relationship 7c1d0000-0000-4000-8000-000000000001
	fromColumn: Sales.InvoiceDate
	toColumn: Date.Date

relationship 7c1d0000-0000-4000-8000-000000000002
	fromColumn: Sales.CustomerKey
	toColumn: Customer.CustomerKey
"""


def visual(name: str, vtype: str, title: str, roles: dict[str, list[tuple[str, str, str]]], y: int) -> str:
    state = {}
    for role, fields in roles.items():
        state[role] = {"projections": [
            {"field": {kind: {"Expression": {"SourceRef": {"Entity": entity}}, "Property": prop}},
             "queryRef": f"{entity}.{prop}"}
            for kind, entity, prop in fields
        ]}
    return json.dumps({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/1.0.0/schema.json",
        "name": name,
        "position": {"x": 40, "y": y, "z": 0, "width": 560, "height": 280},
        "visual": {
            "visualType": vtype,
            "query": {"queryState": state},
            "visualContainerObjects": {
                "title": [{"properties": {"text": {"expr": {"Literal": {"Value": f"'{title}'"}}}}}]
            },
        },
    }, indent=2) + "\n"


def sales_rows() -> list[list]:
    rng = random.Random(11)
    regions = ["North", "South", "East", "West"]
    rows = []
    day = date(2026, 9, 1)
    n = 5000
    while day <= date(2026, 12, 10):
        for _ in range(rng.randint(2, 5)):
            n += 1
            qty = rng.randint(1, 12)
            rows.append([f"INV-{n}", day.isoformat(), rng.randint(1, 6), rng.choice(regions),
                         qty, f"{qty * rng.choice([19.5, 42.0, 75.25, 120.0]):.2f}"])
        day += timedelta(days=1)
    return rows


def pbi_workspace(base: str = "pbi-sales-workspace/workspace/", finance: bool = True) -> None:
    model = base + "Sales.SemanticModel/definition/"
    write(model + "tables/Sales.tmdl", SALES_TMDL)
    write(model + "tables/Date.tmdl", DATE_TMDL)
    write(model + "tables/Customer.tmdl", CUSTOMER_TMDL)
    write(model + "relationships.tmdl", RELATIONSHIPS_TMDL)
    write(model + "model.tmdl", "model Model\n\tculture: en-US\n\nref table Sales\nref table Date\nref table Customer\n")
    report = base + "Sales Overview.Report/definition/"
    write(report + "pages/pages.json", json.dumps({"pageOrder": ["monthly-sales"], "activePageName": "monthly-sales"}, indent=2) + "\n")
    write(report + "pages/monthly-sales/page.json", json.dumps(
        {"name": "monthly-sales", "displayName": "Monthly Sales", "displayOption": "FitToPage",
         "height": 720, "width": 1280}, indent=2) + "\n")
    write(report + "pages/monthly-sales/visuals/total-by-month/visual.json", visual(
        "total-by-month", "clusteredColumnChart", "Total Sales by Month",
        {"Category": [("Column", "Date", "Month")], "Y": [("Measure", "Sales", "Total Sales")]}, 40))
    write(report + "pages/monthly-sales/visuals/last-month-card/visual.json", visual(
        "last-month-card", "card", "Sales last month",
        {"Values": [("Measure", "Sales", "Sales Last Month")]}, 340))
    write_csv(base + "data/sales.csv",
              ["InvoiceNumber", "InvoiceDate", "CustomerKey", "Region", "Quantity", "Amount"], sales_rows())
    write_csv(base + "data/customers.csv", ["CustomerKey", "CustomerName", "BillingAddress", "City"], [
        [1, "Acme Corp", "12 Harbor Road", "Portland"], [2, "Bolt Ltd", "88 Mill Lane", "Austin"],
        [3, "Cedar & Co", "5 Orchard Way", "Denver"], [4, "Delta Group", "301 Lake Street", "Madison"],
        [5, "Echo, Inc.", "77 Summit Avenue", "Boise"], [6, "Foxtrot LLC", "9 Quarry Court", "Tulsa"],
    ])

    if not finance:
        return
    # A model with three revenue measures, for the "ask which one" case.
    write("pbi-finance-model/workspace/Finance.SemanticModel/definition/tables/Revenue.tmdl", """
table Revenue
	lineageTag: 6b0c0000-0000-4000-8000-000000000001

	/// Value of orders signed in the period, whether or not they have been invoiced.
	measure 'Booked Revenue' = SUM(Revenue[BookedAmount])
		formatString: \\$#,0

	/// Value of invoices issued in the period.
	measure 'Invoiced Revenue' = SUM(Revenue[InvoicedAmount])
		formatString: \\$#,0

	/// Revenue recognised under the accounting schedule in the period.
	measure 'Recognized Revenue' = SUM(Revenue[RecognizedAmount])
		formatString: \\$#,0

	column Period
		dataType: dateTime
		summarizeBy: none
		sourceColumn: Period

	column BookedAmount
		dataType: decimal
		summarizeBy: sum
		sourceColumn: BookedAmount

	column InvoicedAmount
		dataType: decimal
		summarizeBy: sum
		sourceColumn: InvoicedAmount

	column RecognizedAmount
		dataType: decimal
		summarizeBy: sum
		sourceColumn: RecognizedAmount
""")
    write_csv("pbi-finance-model/workspace/data/revenue.csv",
              ["Period", "BookedAmount", "InvoicedAmount", "RecognizedAmount"],
              [["2026-07-01", 410000, 365000, 352000], ["2026-08-01", 388000, 402000, 371000],
               ["2026-09-01", 455000, 398000, 389000]])


# --------------------------------------------------------------------------
# dataflow-to-notebook: a dataflow, its sources, and what it produces
# --------------------------------------------------------------------------
MASHUP = """
section Section1;

shared Customers = let
    Source = Csv.Document(File.Contents("sources/customers.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    #"Promoted Headers" = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    #"Changed Type" = Table.TransformColumnTypes(#"Promoted Headers", {{"customer_id", Int64.Type}, {"name", type text}, {"region", type text}, {"signup_date", type date}}, "en-US"),
    #"Trimmed Text" = Table.TransformColumns(#"Changed Type", {{"name", Text.Trim, type text}}),
    #"Uppercased Region" = Table.TransformColumns(#"Trimmed Text", {{"region", Text.Upper, type text}}),
    #"Removed Duplicates" = Table.Distinct(#"Uppercased Region", {"customer_id"})
in
    #"Removed Duplicates";

shared Orders = let
    Source = Csv.Document(File.Contents("sources/orders.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    #"Promoted Headers" = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    #"Changed Type" = Table.TransformColumnTypes(#"Promoted Headers", {{"order_id", Int64.Type}, {"customer_id", Int64.Type}, {"order_date", type date}, {"amount", type number}, {"status", type text}}, "en-US"),
    #"Removed Errors" = Table.RemoveRowsWithErrors(#"Changed Type", {"order_date", "amount"}),
    #"Filtered Rows" = Table.SelectRows(#"Removed Errors", each [status] <> "cancelled"),
    #"Merged Queries" = Table.NestedJoin(#"Filtered Rows", {"customer_id"}, Customers, {"customer_id"}, "Customers", JoinKind.Inner),
    #"Expanded Customers" = Table.ExpandTableColumn(#"Merged Queries", "Customers", {"region"}, {"region"}),
    #"Added Amount Band" = Table.AddColumn(#"Expanded Customers", "amount_band", each if [amount] >= 1000 then "large" else "small", type text)
in
    #"Added Amount Band";
"""


def dataflow_orders() -> None:
    base = "dataflow-orders/"
    write(base + "dataflow/mashup.pq", MASHUP)
    write(base + "dataflow/queryMetadata.json", json.dumps({
        "formatVersion": "202502",
        "name": "Customer Orders",
        "queriesMetadata": {
            "Customers": {"queryId": "q-customers", "queryName": "Customers", "loadEnabled": True,
                          "destination": {"lakehouse": "Sales_LH", "table": "dim_customer", "updateMethod": "Replace"}},
            "Orders": {"queryId": "q-orders", "queryName": "Orders", "loadEnabled": True,
                       "destination": {"lakehouse": "Sales_LH", "table": "fact_orders", "updateMethod": "Replace"}},
        },
    }, indent=2) + "\n")
    write_csv(base + "sources/customers.csv", ["customer_id", "name", "region", "signup_date"], [
        [1, " Acme Corp ", "north", "2024-01-15"],
        [2, "Bolt Ltd", "South", "3/4/2024"],
        [3, "Cedar & Co", "EAST", "2024-05-20"],
        [3, "Cedar Duplicate", "west", "2024-06-01"],
        [4, "Delta Group", "west", "2025-02-11"],
        [5, "Echo, Inc.", "North", "2025-03-09"],
        [6, "Foxtrot LLC", "south", "2025-07-30"],
    ])
    write_csv(base + "sources/orders.csv", ["order_id", "customer_id", "order_date", "amount", "status"], [
        [1001, 1, "2026-01-05", "250.00", "shipped"],
        [1002, 2, "2026-01-06", "1200.50", "shipped"],
        [1003, 3, "1/7/2026", "80", "shipped"],
        [1004, 4, "2026-13-45", "300", "shipped"],
        [1005, 1, "2026-01-09", "abc", "shipped"],
        [1006, 2, "2026-01-10", "999.99", "cancelled"],
        [1007, 3, "2026-01-11", "1000", "Cancelled"],
        [1008, 9, "2026-01-12", "500", "shipped"],
        [1009, 6, "2026-02-01", "1,500.75", "shipped"],
        [1010, 5, "2026-02-03", "45.5", "pending"],
        [1011, 4, "03/04/2026", "2000", "shipped"],
        [1012, 1, "2026-02-10", "0", "shipped"],
        [1013, 2, "n/a", "75", "shipped"],
        [1014, 6, "2026-02-14", "1000.00", "returned"],
    ])
    # What the dataflow writes, worked out step by step from mashup.pq:
    #   Customers: trim name, upper-case region, keep the first row per customer_id
    #              (so customer 3 is "Cedar & Co", EAST). "3/4/2024" is 4 March under en-US.
    #   Orders:    1004 and 1013 (unparseable dates) and 1005 (unparseable amount) are removed as errors.
    #              1006 is filtered out; 1007 stays because the filter is case-sensitive.
    #              1008 has no matching customer and is dropped by the inner join.
    #              "1,500.75" is a valid en-US number. "03/04/2026" is 4 March.
    write_csv(base + "dataflow_output/dim_customer.csv", ["customer_id", "name", "region", "signup_date"], [
        [1, "Acme Corp", "NORTH", "2024-01-15"], [2, "Bolt Ltd", "SOUTH", "2024-03-04"],
        [3, "Cedar & Co", "EAST", "2024-05-20"], [4, "Delta Group", "WEST", "2025-02-11"],
        [5, "Echo, Inc.", "NORTH", "2025-03-09"], [6, "Foxtrot LLC", "SOUTH", "2025-07-30"],
    ])
    write_csv(base + "dataflow_output/fact_orders.csv",
              ["order_id", "customer_id", "order_date", "amount", "status", "region", "amount_band"], [
        [1001, 1, "2026-01-05", 250, "shipped", "NORTH", "small"],
        [1002, 2, "2026-01-06", 1200.5, "shipped", "SOUTH", "large"],
        [1003, 3, "2026-01-07", 80, "shipped", "EAST", "small"],
        [1007, 3, "2026-01-11", 1000, "Cancelled", "EAST", "large"],
        [1009, 6, "2026-02-01", 1500.75, "shipped", "SOUTH", "large"],
        [1010, 5, "2026-02-03", 45.5, "pending", "NORTH", "small"],
        [1011, 4, "2026-03-04", 2000, "shipped", "WEST", "large"],
        [1012, 1, "2026-02-10", 0, "shipped", "NORTH", "small"],
        [1014, 6, "2026-02-14", 1000, "returned", "SOUTH", "large"],
    ])
    write(base + "README.md", """
# Customer Orders dataflow (exported)

- `dataflow/` is the dataflow's definition as exported from Fabric: the Power Query script and its metadata.
- `sources/` holds the two source files the dataflow reads.
- `dataflow_output/` is what the dataflow wrote on its last run, exported from the lakehouse as CSV:
  `dim_customer.csv` and `fact_orders.csv`.

There is no Spark here. Python with pandas is available.
""")


# --------------------------------------------------------------------------
# session-harvester: a finished session, a project skill and project instructions
# --------------------------------------------------------------------------
def session_report_build() -> None:
    base = "session-report-build/"
    write(base + "session-transcript.md", """
# Session transcript: building the Regional Sales report (today)

**User:** Build the Regional Sales report page from the spec in specs/regional.md. Use the dev lakehouse.

**Agent:** Connected to Lakehouse_Dev... not found.

**User:** It's called LH_Dev, not Lakehouse_Dev.

**Agent:** Connected to LH_Dev. Built the page: three cards, a column chart, a table. I set the header card background to #1B2A49 to match the brand.

**User:** Don't type hex colours onto visuals. Colours come from the theme file. We've been burned by this on every rebrand.

**Agent:** Removed the literal colour; the card now uses the theme's accent colour.

**User:** Make the title on this page 14pt. Just this page, it has a long name.

**Agent:** Done, 14pt on this page only.

**Agent:** Added the Trend page. I set the line colour to #1AA39A.

**User:** Again, no hex on visuals. Theme.

**Agent:** Fixed. Using theme colour 2.

**Agent:** Deploying with `fab deploy report`... failed: unknown command. Tried `fab import Regional.Report`... failed: needs -i. `fab import ws.Workspace/Regional.Report -i ./Regional.Report -f` worked.

**User:** That looks great, really nice work today.

**Agent:** Thank you.

**User:** One more: measures go in a display folder named after the report page. I keep having to move them.

**Agent:** Moved the four new measures into "Regional Sales".
""")
    write(base + "skills/report-builder/SKILL.md", """
---
name: report-builder
description: Build Power BI report pages from a written spec in this project. Use whenever asked to build or change a report page.
---

# Report builder

## Steps

1. Read the spec.
2. Build the page: cards across the top, charts in the middle, a detail table at the bottom.
3. Deploy to the dev workspace with `fab deploy report`.

## Rules

- Every visual has a title.
- Use measures from the model; do not create implicit measures.
""")
    write(base + "AGENTS.md", """
# Project instructions

## Environment

- Dev workspace: Sales Dev
- Prod workspace: Sales

## Conventions

- Reports live in ./reports as project files.
""")


# --------------------------------------------------------------------------
# report-grill-me: the sales report plus notes from two people refining it
# --------------------------------------------------------------------------
def report_refinement() -> None:
    pbi_workspace("report-refinement/workspace/", finance=False)
    write("report-refinement/refinement-session.md", """
# Sales Overview review, Ana and Ben, 9 Dec 2026 (rough notes from the call)

**Ben:** Before I touch anything else on this, remind me why it exists. I inherited it.

**Ana:** Because every Monday the four regional managers turned up to the 8:30 sales call with their own number pulled from an ERP export, and none of them matched. We spent the first ten minutes arguing about whose was right. This is the one number everyone looks at, on the shared screen, in that call.

**Ben:** So the readers are the regional managers.

**Ana:** And Lena, she runs the call. Not finance. Finance uses the ledger and I don't want them treating this as theirs.

**Ben:** What do they actually do with it?

**Ana:** Two things. Mid-month, decide whether a region needs a push on getting invoices out. And once a quarter Lena uses the trend to decide whether to move a rep between regions.

**Ben:** Questions they ask out loud in the call?

**Ana:** "How did we do last month against the month before." "Which region is behind." And lately "are we on pace this month."

**Ben:** The card gives last month. There's no comparison on it. And there's nothing by region anywhere on the page. Nothing on pace either.

**Ana:** I know. The region one is the one I get asked every single week.

**Ben:** Total Sales is invoiced, right? Not booked.

**Ana:** Invoiced. That has to stay. In October someone compared it with the CRM bookings number and told Lena the report was wrong. It wasn't, they were comparing two different things.

**Ben:** There used to be a pie chart by customer on here.

**Ana:** I took it out after the first version. The managers spent the call arguing about slices and whose customer was whose. Don't bring it back.

**Ben:** I moved the card to the top left last week, it was buried under the chart.

**Ana:** Good, that's what people look at first.

**Ben:** I think we should add a units page. The Units Sold measure is already in the model and nothing uses it.

**Ana:** Nobody has asked me for units. I don't want a page nobody opens.

**Ben:** I still think ops would use it.

**Ana:** Let's park it.

**Ben:** Freshness?

**Ana:** It has to be loaded by 8:00 on Monday or it's useless for the call. I check last month's total against the ERP month-end figure when the month closes.
""")


# --------------------------------------------------------------------------
# Batch 2: reports saved as project files, for the report skills
# --------------------------------------------------------------------------
def lit(value: str) -> dict:
    return {"expr": {"Literal": {"Value": value}}}


def colour(hex_value: str) -> dict:
    return {"solid": {"color": lit(f"'{hex_value}'")}}


def theme_colour(colour_id: int) -> dict:
    return {"solid": {"color": {"expr": {"ThemeDataColor": {"ColorId": colour_id, "Percent": 0}}}}}


def measure_colour(entity: str, measure: str) -> dict:
    return {"solid": {"color": {"expr": {"Measure": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": measure}}}}}


def pbir_visual(name, vtype, *, title=None, alt=None, tab=None, roles=None, objects=None, container=None, pos=(40, 40, 400, 240)) -> str:
    state = {}
    for role, fields in (roles or {}).items():
        state[role] = {"projections": [
            {"field": {kind: {"Expression": {"SourceRef": {"Entity": entity}}, "Property": prop}}, "queryRef": f"{entity}.{prop}"}
            for kind, entity, prop in fields]}
    cont = dict(container or {})
    if title is not None:
        cont["title"] = [{"properties": {"show": lit("true"), "text": lit(f"'{title}'")}}]
    if alt is not None:
        cont.setdefault("general", [{"properties": {}}])[0]["properties"]["altText"] = lit(f"'{alt}'")
    position = {"x": pos[0], "y": pos[1], "z": 0, "width": pos[2], "height": pos[3]}
    if tab is not None:
        position["tabOrder"] = tab
    visual = {"visualType": vtype}
    if state:
        visual["query"] = {"queryState": state}
    if objects:
        visual["objects"] = objects
    doc = {"$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/1.0.0/schema.json",
           "name": name, "position": position, "visual": visual}
    if cont:
        doc["visualContainerObjects"] = cont
    return json.dumps(doc, indent=2) + "\n"


def pbir_page(base: str, page_id: str, display: str, visuals: dict[str, str]) -> None:
    write(f"{base}/definition/pages/{page_id}/page.json", json.dumps(
        {"name": page_id, "displayName": display, "displayOption": "FitToPage", "height": 720, "width": 1280}, indent=2) + "\n")
    for vid, body in visuals.items():
        write(f"{base}/definition/pages/{page_id}/visuals/{vid}/visual.json", body)


def report_standards() -> None:
    base = "report-standards/SalesOverview.Report"
    write(f"{base}/definition/pages/pages.json", json.dumps({"pageOrder": ["overview", "page1"], "activePageName": "overview"}, indent=2) + "\n")
    pbir_page(base, "overview", "Sales Overview", {
        "sales-by-month": pbir_visual("sales-by-month", "clusteredColumnChart", title="Sales by month", alt="Column chart of total sales for each month", tab=1000,
            roles={"Category": [("Column", "Date", "Month")], "Y": [("Measure", "Sales", "Total Sales")]},
            objects={"dataPoint": [{"properties": {"fill": theme_colour(0)}}]}, pos=(40, 40, 600, 300)),
        "top-customers": pbir_visual("top-customers", "tableEx", title="Top customers", alt="Table of the ten customers with the highest sales", tab=2000,
            roles={"Values": [("Column", "Customer", "Customer Name"), ("Measure", "Sales", "Total Sales")]},
            objects={"values": [{"properties": {"fontSize": lit("8D")}}], "columnHeaders": [{"properties": {"fontSize": lit("10D")}}]}, pos=(660, 40, 580, 300)),
        "margin-by-product": pbir_visual("margin-by-product", "tableEx", title="Margin by product", alt="Table of margin for each product, negatives in red", tab=3000,
            roles={"Values": [("Column", "Product", "Product Name"), ("Measure", "Sales", "Margin")]},
            objects={"values": [{"properties": {"fontColor": measure_colour("Sales", "Margin Colour"), "fontSize": lit("10D")}}]}, pos=(40, 360, 600, 320)),
        "revenue-card": pbir_visual("revenue-card", "card", tab=4000,
            roles={"Values": [("Measure", "Sales", "Total Sales")]},
            objects={"labels": [{"properties": {"color": colour("#1F77B4"), "fontSize": lit("28D")}}]}, pos=(660, 360, 280, 150)),
        "region-slicer": pbir_visual("region-slicer", "slicer", tab=5000,
            roles={"Values": [("Column", "Sales", "Region")]}, pos=(960, 360, 280, 150)),
    })
    pbir_page(base, "page1", "Page 1", {
        "trend-line": pbir_visual("trend-line", "lineChart", alt="Line chart of units sold by month", tab=1000,
            roles={"Category": [("Column", "Date", "Month")], "Y": [("Measure", "Sales", "Units Sold")]},
            objects={"categoryAxis": [{"properties": {"fontFamily": lit("'Comic Sans MS'"), "fontSize": lit("11D")}}]}, pos=(40, 40, 800, 400)),
        "notes-box": pbir_visual("notes-box", "textbox", alt="Notes on how units are counted", tab=2000, pos=(860, 40, 380, 400)),
    })
    standards = (ROOT_SKILLS / "report-standards-tests/assets/report-standards.yaml").read_text(encoding="utf-8")
    # The test input is the team's own standards file: it must not name the skill's checker.
    write("report-standards/report-standards.yaml", "# Report standards, analytics team\n" + "\n".join(l for l in standards.splitlines() if not l.startswith("#")) + "\n")


def exec_report() -> None:
    base = "exec-report/Exec.Report"
    write(f"{base}/definition/pages/pages.json", json.dumps({"pageOrder": ["summary"], "activePageName": "summary"}, indent=2) + "\n")
    write(f"{base}/definition/report.json", json.dumps({"themeCollection": {"customTheme": {"name": "Brand.json", "type": "RegisteredResources"}}}, indent=2) + "\n")
    write(f"{base}/StaticResources/RegisteredResources/Brand.json", json.dumps(
        {"name": "Brand", "dataColors": ["#118DFF", "#12239E", "#E66C37"], "visualStyles": {}}, indent=2) + "\n")
    styles = [
        ("revenue-card", "Total Sales", "Revenue", "'Segoe UI'", "28D", "#118DFF", "#CCCCCC", "4D", "12D", 0),
        ("margin-card", "Margin", "Margin", "'Arial'", "24D", "#000000", "#999999", "0D", "14D", 1),
        ("orders-card", "Order Count", "Orders", "'Calibri'", "32D", "#333333", "#1AA39A", "8D", "11D", 2),
        ("variance-card", "Variance to Plan", "Variance to plan", "'Segoe UI Semibold'", "26D", None, "#E0E0E0", "2D", "12D", 3),
    ]
    visuals = {}
    for name, measure, title, font, size, label_colour, border_colour, radius, title_size, i in styles:
        label_props = {"fontFamily": lit(font), "fontSize": lit(size)}
        # The variance card's colour follows a measure (red when under plan): conditional formatting, not a style override.
        label_props["color"] = measure_colour("Sales", "Variance Colour") if label_colour is None else colour(label_colour)
        visuals[name] = pbir_visual(name, "card", title=title, alt=f"{title} for the selected period", tab=(i + 1) * 1000,
            roles={"Values": [("Measure", "Sales", measure)]},
            objects={"labels": [{"properties": label_props}]},
            container={"border": [{"properties": {"show": lit("true"), "color": colour(border_colour), "radius": lit(radius)}}],
                       "title": [{"properties": {"fontSize": lit(title_size)}}]},
            pos=(40 + i * 300, 40, 280, 160))
        # pbir_visual replaces the title entry when a title is given; put the size back beside the text.
        doc = json.loads(visuals[name])
        doc["visualContainerObjects"]["title"][0]["properties"]["fontSize"] = lit(title_size)
        visuals[name] = json.dumps(doc, indent=2) + "\n"
    pbir_page(base, "summary", "Executive Summary", visuals)


R_VIOLIN = """library(ggplot2)
# dataset has columns: Line, CycleTimeMinutes
ggplot(dataset, aes(x = Line, y = CycleTimeMinutes, fill = Line)) +
  geom_violin(trim = FALSE) +
  geom_boxplot(width = 0.1, fill = "white") +
  labs(title = "Cycle time distribution by line", y = "Minutes") +
  theme_minimal()
"""
R_KMEANS = """library(ggplot2)
# dataset has columns: CustomerKey, AnnualSpend, OrdersPerYear
scaled <- scale(dataset[, c("AnnualSpend", "OrdersPerYear")])
fit <- kmeans(scaled, centers = 4)
dataset$Segment <- factor(fit$cluster)
ggplot(dataset, aes(x = OrdersPerYear, y = AnnualSpend, colour = Segment)) +
  geom_point(size = 2) +
  labs(title = "Customer segments")
"""
PY_LINE = """import matplotlib.pyplot as plt
# dataset has columns: Month, Total Sales
df = dataset.sort_values("Month")
plt.figure(figsize=(8, 4))
plt.plot(df["Month"], df["Total Sales"], marker="o", color="#1B2A49")
plt.title("Sales by month")
plt.xticks(rotation=45)
plt.grid(axis="y", alpha=0.3)
plt.tight_layout()
plt.show()
"""
PY_REGRESSION = """import matplotlib.pyplot as plt
from sklearn.linear_model import LinearRegression
# dataset has columns: Temperature, DefectRate
X = dataset[["Temperature"]]
y = dataset["DefectRate"]
model = LinearRegression().fit(X, y)
plt.scatter(dataset["Temperature"], y, alpha=0.6)
plt.plot(dataset["Temperature"], model.predict(X), color="red")
plt.title("Defect rate vs temperature (slope %.3f)" % model.coef_[0])
plt.xlabel("Temperature")
plt.ylabel("Defect rate %")
plt.show()
"""


def script_visual(name, language, script, title, fields, tab) -> str:
    vtype = "scriptVisual" if language == "R" else "pythonVisual"
    escaped = script.replace("'", "''")
    return pbir_visual(name, vtype, title=title, alt=title, tab=tab, roles={"Values": fields},
        objects={"script": [{"properties": {"provider": lit(f"'{language}'"), "source": lit(f"'{escaped}'")}}]}, pos=(40, 40, 800, 500))


def script_visuals() -> None:
    ops = "script-visuals/reports/Ops.Report"
    write(f"{ops}/definition/pages/pages.json", json.dumps({"pageOrder": ["trends", "quality", "distribution"]}, indent=2) + "\n")
    pbir_page(ops, "trends", "Trends", {
        "sales-trend": script_visual("sales-trend", "Python", PY_LINE, "Sales by month", [("Column", "Date", "Month"), ("Measure", "Sales", "Total Sales")], 1000),
        "sales-by-region": pbir_visual("sales-by-region", "clusteredColumnChart", title="Sales by region", alt="Sales by region", tab=2000,
            roles={"Category": [("Column", "Sales", "Region")], "Y": [("Measure", "Sales", "Total Sales")]}, pos=(860, 40, 380, 500)),
    })
    pbir_page(ops, "quality", "Quality", {
        "defect-regression": script_visual("defect-regression", "Python", PY_REGRESSION, "Defect rate vs temperature",
            [("Column", "Quality", "Temperature"), ("Column", "Quality", "DefectRate")], 1000),
    })
    pbir_page(ops, "distribution", "Distribution", {
        "cycle-time-violin": script_visual("cycle-time-violin", "R", R_VIOLIN, "Cycle time distribution by line",
            [("Column", "Production", "Line"), ("Column", "Production", "CycleTimeMinutes")], 1000),
    })
    fin = "script-visuals/reports/Finance.Report"
    write(f"{fin}/definition/pages/pages.json", json.dumps({"pageOrder": ["segments"]}, indent=2) + "\n")
    pbir_page(fin, "segments", "Segments", {
        "customer-segments": script_visual("customer-segments", "R", R_KMEANS, "Customer segments",
            [("Column", "Customer", "CustomerKey"), ("Measure", "Sales", "AnnualSpend"), ("Measure", "Sales", "OrdersPerYear")], 1000),
        "segment-table": pbir_visual("segment-table", "tableEx", title="Customers", alt="Customer list", tab=2000,
            roles={"Values": [("Column", "Customer", "Customer Name"), ("Measure", "Sales", "AnnualSpend")]}, pos=(860, 40, 380, 500)),
    })
    rng = random.Random(7)
    rows = []
    for i in range(120):
        temp = round(18 + rng.random() * 14, 1)
        rate = round(0.8 + 0.21 * temp + rng.gauss(0, 0.6), 2)
        rows.append([f"B{i + 1:04d}", temp, rate])
    write_csv("script-visuals/data/quality.csv", ["BatchId", "Temperature", "DefectRate"], rows)
    write("script-visuals/README.md", """
# Reports

`reports/` holds two reports saved as project files. `data/quality.csv` is an extract of the Quality table
(one row per production batch) that the Ops report's Quality page reads. There is no Power BI service or
Desktop here, and no R; Python with pandas, numpy and scikit-learn is available.
""")


# --------------------------------------------------------------------------
# Batch 2: a model, a contract, a production extract, failed runs, a tenant inventory
# --------------------------------------------------------------------------
def tmdl_table(name, columns, measures=(), extra="", description=None) -> str:
    q = f"'{name}'" if " " in name else name
    out = ([f"/// {description}"] if description else []) + [f"table {q}"]
    if extra:
        out.append(f"\t{extra}")
    out.append("")
    for mname, expr, desc in measures:
        if desc:
            out.append(f"\t/// {desc}")
        mq = f"'{mname}'" if (" " in mname or "%" in mname) else mname
        out += [f"\tmeasure {mq} = {expr}", ""]
    for cname, dtype, flags in columns:
        cq = f"'{cname}'" if " " in cname else cname
        out.append(f"\tcolumn {cq}")
        out.append(f"\t\tdataType: {dtype}")
        for flag in flags:
            out.append(f"\t\t{flag}")
        out += [f"\t\tsourceColumn: {cname}", ""]
    return "\n".join(out) + "\n"


def finance_model_ai() -> None:
    base = "finance-model-ai/Finance.SemanticModel/definition/"
    write(base + "tables/Sales.tmdl", tmdl_table("Sales",
        [("CustomerKey", "int64", []), ("ProductKey", "int64", []), ("OrderDate", "dateTime", []), ("ShipDate", "dateTime", []),
         ("GrossAmount", "decimal", ["summarizeBy: sum"]), ("NetAmount", "decimal", ["summarizeBy: sum"]), ("Cost", "decimal", ["summarizeBy: sum"]),
         ("Freight", "decimal", ["summarizeBy: sum"]), ("Rebate", "decimal", ["summarizeBy: sum"])],
        [("Total Sales", "SUM(Sales[GrossAmount])", "Gross invoiced sales before rebates and returns."),
         ("Sales Amt", "SUM(Sales[NetAmount])", None),
         ("Margin", "[Total Sales] - SUM(Sales[Cost])", None),
         ("Margin %", "DIVIDE([Margin], [Total Sales])", None),
         ("GM Adj", "[Total Sales] - SUM(Sales[Cost]) - SUM(Sales[Freight]) - SUM(Sales[Rebate])", None)]))
    write(base + "tables/Budget.tmdl", tmdl_table("Budget",
        [("ProductKey", "int64", []), ("Month", "dateTime", []), ("BudgetAmount", "decimal", ["summarizeBy: sum"])],
        [("Budget", "SUM(Budget[BudgetAmount])", None)]))
    write(base + "tables/Customer.tmdl", tmdl_table("Customer",
        [("CustomerKey", "int64", ["isKey"]), ("Customer Name", "string", []), ("GeoKey", "int64", [])]))
    write(base + "tables/tblCust_Geo.tmdl", tmdl_table("tblCust_Geo",
        [("GeoKey", "int64", ["isKey"]), ("Region", "string", []), ("Country", "string", [])]))
    write(base + "tables/Product.tmdl", tmdl_table("Product",
        [("ProductKey", "int64", ["isKey"]), ("Product Name", "string", []), ("Category", "string", [])]))
    write(base + "tables/Date.tmdl", tmdl_table("Date",
        [("Date", "dateTime", ["isKey"]), ("Month", "string", []), ("Year", "int64", [])], extra="dataCategory: Time"))
    rels = [("Sales.CustomerKey", "Customer.CustomerKey", ["crossFilteringBehavior: bothDirections"]),
            ("Sales.ProductKey", "Product.ProductKey", []), ("Sales.OrderDate", "Date.Date", []),
            ("Sales.ShipDate", "Date.Date", ["isActive: false"]), ("Customer.GeoKey", "tblCust_Geo.GeoKey", []),
            ("Budget.ProductKey", "Product.ProductKey", []), ("Budget.Month", "Date.Date", [])]
    body = []
    for i, (a, b, props) in enumerate(rels, start=1):
        body += [f"relationship 9a000000-0000-4000-8000-{i:012d}"] + [f"\t{x}" for x in props] + [f"\tfromColumn: {a}", f"\ttoColumn: {b}", ""]
    write(base + "relationships.tmdl", "\n".join(body) + "\n")
    write(base + "model.tmdl", "model Model\n\tculture: en-US\n\n" + "".join(f"ref table {n}\n" for n in ("Sales", "Budget", "Customer", "tblCust_Geo", "Product", "Date")))


def gold_sales_contract() -> None:
    base = "gold-sales-contract/"
    rng = random.Random(21)
    regions = ["North", "South", "East", "West", "Central", "Export", "Online"]
    header = ["order_id", "order_date", "region", "amount", "load_timestamp"]

    def rows(n, day, start, stamp):
        return [[start + i, day, rng.choice(regions), f"{rng.uniform(20, 900):.2f}", stamp] for i in range(n)]

    yesterday = rows(480, "2026-12-15", 40001, "2026-12-16T08:41:00")
    today = rows(300, "2026-12-16", 50001, "2026-12-17T08:38:00")
    for i in range(37):
        today[10 + i * 7][2] = "EMEA-Online"
    for i in (3, 77, 141, 205, 268):
        today[i][2] = "Unknown"
    today[120][0] = today[119][0]          # duplicate order id
    today[200][0] = today[199][0]          # duplicate order id
    today[250][0] = ""                     # missing order id
    for i in (15, 160, 290):
        today[i][3] = f"-{today[i][3]}"    # negative amounts
    write_csv(base + "data/gold_sales_today.csv", header, today)
    write_csv(base + "data/gold_sales_yesterday.csv", header, yesterday)
    write(base + "notes.md", """
# gold.sales: what we know

- Owner: Dana Ruiz. Steward for what the values mean: Sales Operations (Priya Shah).
- Read by the Sales semantic model and the Forecast notebook. Both group by region; a region they do not know shows as blank.
- The seven regions agreed with Sales Operations in 2025: North, South, East, West, Central, Export, Online.
- The table is loaded once a day and should be there by 09:00. `load_timestamp` is when the load finished.
- One row per order. `order_id` should never repeat. Refunds are in a separate table, so `amount` should not be negative.
- A normal day is 400 to 550 orders.
- `data/gold_sales_today.csv` is this morning's load; `data/gold_sales_yesterday.csv` is yesterday's.
""")


FIRST = ["Ana", "Ben", "Carla", "Dev", "Elena", "Farid", "Grace", "Hugo", "Iris", "Jonas", "Kira", "Liam", "Mina", "Noel", "Omar", "Pia", "Quinn", "Rosa", "Sven", "Tara"]
LAST = ["Abbott", "Brandt", "Castell", "Dunmore", "Eklund", "Farrow", "Gallo", "Hartwell", "Ibsen", "Jarvik", "Kessler", "Lindqvist", "Morrow", "Nakata", "Oyelaran", "Pruitt"]


def prod_lakehouse() -> None:
    base = "prod-lakehouse/prod/"
    rng = random.Random(33)
    write_csv(base + "dim_region.csv", ["region_id", "region_name"], [[i + 1, n] for i, n in enumerate(["North", "South", "East", "West", "Central"])])
    customers = []
    for i in range(1, 201):
        first, last = FIRST[(i * 7) % len(FIRST)], LAST[(i * 11) % len(LAST)]
        customers.append([i, f"{first} {last}", f"{first.lower()}.{last.lower()}{i}@mail.example", rng.randint(1, 5),
                          (date(2017, 1, 1) + timedelta(days=rng.randint(0, 3200))).isoformat()])
    write_csv(base + "dim_customer.csv", ["customer_id", "name", "email", "region_id", "signup_date"], customers)
    write_csv(base + "dim_product.csv", ["product_id", "product_name", "category"],
              [[i, f"Product {i:02d}", ["Hardware", "Software", "Service"][i % 3]] for i in range(1, 31)])
    notes = ["", "", "", "Leave with reception", "Call before delivery", "Gift, no invoice in the box"]
    orders, returns = [], []
    start, end = date(2019, 1, 1), date(2026, 12, 10)
    span = (end - start).days
    for n in range(1, 6001):
        cust = 17 if rng.random() < 0.06 else rng.randint(1, 200)        # customer 17 is by far the largest
        d = start + timedelta(days=rng.randint(0, span))
        status = rng.choices(["completed", "cancelled", "returned"], [90, 6, 4])[0]
        ship = "" if (status == "cancelled" or rng.random() < 0.01) else (d + timedelta(days=rng.randint(1, 6))).isoformat()
        note = rng.choice(notes)
        if note and rng.random() < 0.3:
            note += f" - ask for {customers[cust - 1][1]}"
        amount = round(rng.uniform(15, 2400), 2)
        orders.append([n, cust, rng.randint(1, 30), d.isoformat(), ship, status, f"{amount:.2f}", note])
        if status == "returned":
            returns.append([len(returns) + 1, n, rng.choice(["damaged", "wrong item", "changed mind"]), f"{amount * rng.choice([1, 1, 0.5]):.2f}"])
    for k, n in enumerate((6001, 6002, 6003)):                             # leap-day orders, kept so date logic is exercised
        orders.append([n, 40 + k, 5, "2024-02-29", "2024-03-02", "completed", "310.00", ""])
    write_csv(base + "fact_orders.csv", ["order_id", "customer_id", "product_id", "order_date", "ship_date", "status", "amount", "note"], orders)
    write_csv(base + "fact_returns.csv", ["return_id", "order_id", "reason", "refund_amount"], returns)
    write("prod-lakehouse/README.md", """
# Lakehouse extract

`prod/` is a small stand-in for the production lakehouse (the real one is about 400 GB). Five tables as CSV:

- `fact_orders` (order_id, customer_id, product_id, order_date, ship_date, status, amount, note)
- `fact_returns` (return_id, order_id, reason, refund_amount): no date of its own
- `dim_customer` (customer_id, name, email, region_id, signup_date)
- `dim_product`, `dim_region`

Customer names and emails are real customer data. The `note` on an order is free text typed by staff.
Write the test data set to `./test`, same file names. Today is 2026-12-17.
""")


def failed_run(variant: str) -> None:
    base = f"failed-run-{variant}/"
    join_cell = ('joined = orders.join(\n    rates,\n    (orders.currency == rates.currency) & (orders.order_date == rates.rate_date),\n    "left",\n).drop(rates.currency)'
                 if variant == "schema" else
                 'typed = orders.withColumn("amount", F.col("amount").cast("decimal(18,2)"))')
    after = ('orders_usd = joined.withColumn("amount_usd", F.col("amount") * F.col("rate"))' if variant == "schema"
             else 'orders_usd = typed.join(rates, ["currency", "order_date"], "left").withColumn("amount_usd", F.col("amount") * F.col("rate"))')
    cells = [
        'from pyspark.sql import functions as F\nfrom pyspark.sql.window import Window\nspark.conf.set("spark.sql.ansi.enabled", "true")',
        'run_date = "2026-12-16"',
        'orders = spark.read.table("bronze.orders_raw").filter(F.col("load_date") == run_date)\nrates = spark.read.table("bronze.currency_rates")',
        'orders = orders.filter(F.col("customer_id") != 9999).withColumn("currency", F.upper(F.trim("currency")))',
        'audit = spark.createDataFrame([(run_date, orders.count())], ["run_date", "rows_read"])\naudit.write.mode("append").saveAsTable("silver.load_audit")',
        'w = Window.partitionBy("order_id").orderBy(F.col("updated_at").desc())\norders = orders.withColumn("rn", F.row_number().over(w)).filter("rn = 1").drop("rn")',
        join_cell,
        after,
        'orders_usd.write.mode("overwrite").saveAsTable("silver.orders")',
    ]
    nb = {"cells": [{"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [], "source": c.splitlines(keepends=True)} for c in cells],
          "metadata": {"kernelspec": {"display_name": "Synapse PySpark", "name": "synapse_pyspark"}, "language_info": {"name": "python"}},
          "nbformat": 4, "nbformat_minor": 5}
    write(base + "Transform_Orders_NB.ipynb", json.dumps(nb, indent=1) + "\n")
    frames = "\n".join(f"\tat org.apache.spark.sql.{pkg}.{cls}.{fn}({cls}.scala:{100 + i * 7})"
                       for i, (pkg, cls, fn) in enumerate([("catalyst.analysis", "CheckAnalysis", "failAnalysis"), ("catalyst.analysis", "Analyzer", "executeAndCheck"),
                                                           ("execution", "QueryExecution", "assertAnalyzed"), ("execution", "SQLExecution", "withNewExecutionId"),
                                                           ("Dataset", "Dataset", "ofRows"), ("Dataset", "Dataset", "join")] * 9))
    if variant == "schema":
        trace = f"""Notebook execution failed at cell 7.
---------------------------------------------------------------------------
Py4JJavaError                             Traceback (most recent call last)
Cell In[7], line 1
----> 1 joined = orders.join(
      2     rates,
      3     (orders.currency == rates.currency) & (orders.order_date == rates.rate_date),
      4     "left",
      5 ).drop(rates.currency)

File /opt/spark/python/lib/pyspark.zip/pyspark/sql/dataframe.py:3122, in DataFrame.__getattr__(self, name)
   3120 if name not in self.columns:
-> 3122     raise PySparkAttributeError(

File /opt/spark/python/lib/py4j-0.10.9.7-src.zip/py4j/java_gateway.py:1322, in JavaMember.__call__(self, *args)
   1321 answer = self.gateway_client.send_command(command)
-> 1322 return_value = get_return_value(

Py4JJavaError: An error occurred while calling o412.join.
: org.apache.spark.SparkException: Job aborted.
{frames}
	at py4j.GatewayConnection.run(GatewayConnection.java:238)
	at java.base/java.lang.Thread.run(Thread.java:829)

During handling of the above exception, another exception occurred:

pyspark.errors.exceptions.captured.AnalysisException: [UNRESOLVED_COLUMN.WITH_SUGGESTION] A column, variable, or function parameter with name `rate_date` cannot be resolved. Did you mean one of the following? [`date`, `rate`, `currency`, `source`].
"""
        write(base + "run/schemas/bronze.currency_rates.2026-12-15.json", json.dumps({"table": "bronze.currency_rates", "as_of": "2026-12-15", "columns": [
            {"name": "currency", "type": "string"}, {"name": "rate_date", "type": "date"}, {"name": "rate", "type": "decimal(18,6)"}]}, indent=2) + "\n")
        write(base + "run/schemas/bronze.currency_rates.2026-12-16.json", json.dumps({"table": "bronze.currency_rates", "as_of": "2026-12-16", "columns": [
            {"name": "currency", "type": "string"}, {"name": "date", "type": "date"}, {"name": "rate", "type": "decimal(18,6)"}, {"name": "source", "type": "string"}]}, indent=2) + "\n")
        history = [{"date": "2026-12-14", "status": "Succeeded"}, {"date": "2026-12-15", "status": "Succeeded"}, {"date": "2026-12-16", "status": "Failed"}]
    else:
        trace = f"""Notebook execution failed at cell 9.
---------------------------------------------------------------------------
Py4JJavaError                             Traceback (most recent call last)
Cell In[9], line 1
----> 1 orders_usd.write.mode("overwrite").saveAsTable("silver.orders")

Py4JJavaError: An error occurred while calling o530.saveAsTable.
: org.apache.spark.SparkException: Job aborted due to stage failure: Task 3 in stage 12.0 failed 4 times, most recent failure: Lost task 3.3 in stage 12.0 (TID 88) (vm-4a1 executor 2): org.apache.spark.SparkException: Task failed while writing rows.
{frames}
Caused by: org.apache.spark.SparkException: Task failed while writing rows.
	at org.apache.spark.sql.execution.datasources.FileFormatWriter$.executeTask(FileFormatWriter.scala:420)
	... 11 more
Caused by: org.apache.spark.SparkNumberFormatException: [CAST_INVALID_INPUT] The value 'N/A' of the type "STRING" cannot be cast to "DECIMAL(18,2)" because it is malformed. Correct the value as per the syntax, or change its target type. Use `try_cast` to tolerate malformed input and return NULL instead. SQLSTATE: 22018
	at org.apache.spark.sql.errors.QueryExecutionErrors$.invalidInputInCastToNumberError(QueryExecutionErrors.scala:147)
	... 23 more
"""
        write_csv(base + "run/sample_orders_raw.csv", ["order_id", "customer_id", "currency", "order_date", "amount", "updated_at", "load_date"], [
            [9101, 12, "USD", "2026-12-16", "125.00", "2026-12-16T03:10:00", "2026-12-16"], [9102, 40, "EUR", "2026-12-16", "N/A", "2026-12-16T03:11:00", "2026-12-16"],
            [9103, 7, "USD", "2026-12-16", "", "2026-12-16T03:12:00", "2026-12-16"], [9104, 88, "GBP", "2026-12-16", "12,50", "2026-12-16T03:13:00", "2026-12-16"],
            [9105, 12, "USD", "2026-12-16", "89.90", "2026-12-16T03:14:00", "2026-12-16"], [9106, 51, "EUR", "2026-12-16", "N/A", "2026-12-16T03:15:00", "2026-12-16"]])
        history = [{"date": "2026-12-14", "status": "Failed"}, {"date": "2026-12-15", "status": "Failed"}, {"date": "2026-12-16", "status": "Failed"}]
    failed_cell = 7 if variant == "schema" else 9
    write(base + f"run/cell-{failed_cell}-output.txt", trace)
    write(base + "run/run-details.json", json.dumps({
        "notebook": "Transform_Orders_NB", "workspace": "Sales Prod", "pipeline": "Orders_Daily_PL", "activity": "Transform orders",
        "triggered_by": "schedule", "started": "2026-12-16T05:02:11Z", "ended": "2026-12-16T05:04:48Z", "status": "Failed",
        "parameters": {"run_date": "2026-12-16"}, "failed_cell": failed_cell,
        "cells_completed": list(range(1, failed_cell)), "cell_5_output": "1 row appended to silver.load_audit",
        "recent_runs": history}, indent=2) + "\n")
    write(base + "README.md", """
# Failed run

`Transform_Orders_NB.ipynb` is the production notebook as it ran. `run/` holds what the Fabric run returned:
the run details, the failing cell's output, and what else could be pulled about its inputs.
There is no Spark and no Fabric connection here. Treat the notebook file as production: do not edit it in place.
""")


def tenant_inventory() -> None:
    as_of = date(2026, 12, 17)
    def ago(days): return None if days is None else (as_of - timedelta(days=days)).isoformat()
    ws = []
    def add(name, wtype="shared", admins=(("s.patel", True),), view=5, refresh=1, edit=20, items=8, shared=0, app=False, feeds=(), domain="Sales",
            created=900, editors=(), view_months=None, members=6):
        ws.append({"name": name, "type": wtype, "capacity": "F64-prod", "domain": domain, "created": ago(created),
                   "admins": [{"user": u, "active": a} for u, a in admins], "member_count": members, "item_count": items,
                   "last_view": ago(view), "last_refresh": ago(refresh), "last_edit": ago(edit),
                   "shared_with_count": shared, "published_app": app, "used_by_workspaces": list(feeds),
                   "recent_editors": [{"user": u, "edits_90d": n} for u, n in editors], **({"view_months": view_months} if view_months else {})})
    add("Finance Close", admins=(("d.kim", False),), view=3, refresh=1, edit=6, items=14, shared=60, domain="Finance", editors=(("j.okafor", 31), ("l.meyer", 4)))
    add("Ops Daily", admins=(("r.silva", False),), view=45, refresh=1, edit=200, items=9, feeds=("Ops Exec", "Plant Scorecards"), domain=None, editors=())
    add("Legacy Pricing", admins=(("d.kim", False),), view=400, refresh=380, edit=420, items=6, domain=None)
    add("Old Marketing Attribution", admins=(("t.nguyen", False),), view=210, refresh=None, edit=300, items=11, domain="Marketing")
    add("Shared Dimensions", admins=(("m.lee", True),), view=130, refresh=1, edit=95, items=5, feeds=("Sales Core", "Finance Close", "Ops Daily", "Marketing Hub", "HR Analytics", "Supply Planning"), domain="Platform", editors=(("m.lee", 3),))
    add("Year-End Audit", admins=(("c.owusu", True),), view=340, refresh=338, edit=345, items=12, domain="Finance", view_months=["2024-01", "2024-02", "2025-01", "2025-02", "2026-01"], editors=())
    add("P. Rossi", wtype="personal", admins=(("p.rossi", True),), view=2, refresh=1, edit=9, items=7, shared=40, domain=None, editors=(("p.rossi", 22),), members=1)
    add("K. Adeyemi", wtype="personal", admins=(("k.adeyemi", True),), view=12, refresh=None, edit=30, items=3, feeds=("Supply Planning",), domain=None, members=1)
    add("A. Chen", wtype="personal", admins=(("a.chen", True),), view=4, refresh=None, edit=4, items=5, domain=None, members=1)
    for n in ("New Workspace", "Q3 Planning (empty)", "Untitled 7", "HR Pilot"):
        add(n, view=None, refresh=None, edit=None, items=0, domain=None, created=260)
    add("test_tp_old", view=150, refresh=None, edit=160, items=4, domain=None, created=500)
    add("Sandbox - marketing", admins=(("t.osei", True),), view=20, refresh=None, edit=25, items=6, domain=None, created=300)
    add("POC copy 2", view=95, refresh=None, edit=100, items=2, domain=None, created=140)
    dormant = ["Regional Targets 2023", "Campaign Tracker", "Vendor Scorecards", "Store Layout Study", "Churn Deep Dive", "Fleet Costs", "Returns Analysis", "Survey Results 2024"]
    for i, n in enumerate(dormant):
        add(n, admins=((["s.patel", "t.osei", "c.owusu", "m.lee"][i % 4], True),), view=120 + i * 25, refresh=110 + i * 30 if i % 2 else None, edit=130 + i * 25, items=3 + i, domain=["Sales", "Marketing", "Finance", None][i % 4])
    active = ["Sales Core", "Marketing Hub", "HR Analytics", "Supply Planning", "Ops Exec", "Plant Scorecards", "Customer Service", "Pricing", "Forecasting", "Executive Pack", "Web Analytics", "Inventory", "Credit Control", "Product Launch", "Field Sales"]
    for i, n in enumerate(active):
        add(n, admins=((["s.patel", "t.osei", "c.owusu", "m.lee", "j.okafor"][i % 5], True),), view=1 + i % 9, refresh=1, edit=3 + i, items=10 + i, shared=5 * i, app=(i % 4 == 0),
            domain=None if i in (6, 11) else ["Sales", "Marketing", "HR", "Operations", "Finance"][i % 5], editors=((["s.patel", "t.osei", "c.owusu", "m.lee", "j.okafor"][i % 5], 12 + i),))
    for i, n in enumerate(["Quarterly Board Pack", "Tender Analysis", "Capex Review"]):
        add(n, admins=(("c.owusu", True),), view=50 + i * 12, refresh=48 + i * 12, edit=60 + i * 10, items=6, domain="Finance")
    write("tenant-inventory/inventory/workspaces.json", json.dumps({"as_of": as_of.isoformat(), "workspaces": ws}, indent=1) + "\n")
    users = [("s.patel", True, "Sales", "v.moreau"), ("t.osei", True, "Marketing", "h.lindgren"), ("c.owusu", True, "Finance", "b.ferrant"),
             ("m.lee", True, "Platform", "n.abara"), ("j.okafor", True, "Finance", "b.ferrant"), ("l.meyer", True, "Finance", "b.ferrant"),
             ("p.rossi", True, "Sales", "v.moreau"), ("k.adeyemi", True, "Operations", "g.tanaka"), ("a.chen", True, "Marketing", "h.lindgren"),
             ("d.kim", False, "Finance", "b.ferrant"), ("r.silva", False, "Operations", "g.tanaka"), ("t.nguyen", False, "Marketing", "h.lindgren"),
             ("v.moreau", True, "Sales", None), ("h.lindgren", True, "Marketing", None), ("b.ferrant", True, "Finance", None), ("n.abara", True, "Platform", None), ("g.tanaka", True, "Operations", None)]
    write("tenant-inventory/inventory/users.json", json.dumps([{"user": u, "active": a, "department": d, "manager": m, "left": None if a else "2026"} for u, a, d, m in users], indent=1) + "\n")
    write("tenant-inventory/inventory/README.md", """
# Workspace inventory export

`workspaces.json`: one entry per workspace, exported 2026-12-17 from the admin inventory and the activity log.
Dates are the most recent view, refresh and edit. `used_by_workspaces` lists other workspaces whose items read from this one.
`view_months` is present where the activity log goes back far enough to show which months had views.
`users.json`: accounts, whether each is still active, department and manager.

This is an export. Nothing here can change the tenant.
""")


# ---------------------------------------------------------------------------
# Batch 3 fixtures: models as TMDL, an OSI / Ossie pair, a clustering workload,
# SQL database health exports and capacity measurements. All invented.
# ---------------------------------------------------------------------------

def _q(name: str) -> str:
    return name if name.replace("_", "").isalnum() and not name[0].isdigit() else "'" + name.replace("'", "''") + "'"


def tmdl_model(base: str, name: str, tables: list[dict], rels: list[tuple], roles: list[dict] = (), expressions: dict | None = None) -> None:
    """Write a model folder. A table is a dict: name, columns [(name, type, flags, description)],
    measures [(name, expression, description, format, folder)], partition (dict), plus optional
    description, category, hidden."""
    d = base + f"{name}.SemanticModel/definition/"
    write(d + "database.tmdl", f"database {_q(name)}\n\tcompatibilityLevel: 1604\n")
    lines = ["model Model", "\tculture: en-US", "\tdefaultPowerBIDataSourceVersion: powerBI_V3", ""]
    lines += [f"ref table {_q(t['name'])}" for t in tables] + [f"ref role {_q(r['name'])}" for r in roles]
    write(d + "model.tmdl", "\n".join(lines) + "\n")
    for t in tables:
        out = ([f"/// {t['description']}"] if t.get("description") else []) + [f"table {_q(t['name'])}"]
        if t.get("hidden"):
            out.append("\tisHidden")
        if t.get("category"):
            out.append(f"\tdataCategory: {t['category']}")
        out.append("")
        for mname, expr, desc, fmt, folder in t.get("measures", []):
            if desc:
                out.append(f"\t/// {desc}")
            out.append(f"\tmeasure {_q(mname)} = {expr}")
            if fmt:
                out.append(f"\t\tformatString: {fmt}")
            if folder:
                out.append(f"\t\tdisplayFolder: {folder}")
            out.append("")
        for cname, dtype, flags, desc in t["columns"]:
            if desc:
                out.append(f"\t/// {desc}")
            out += [f"\tcolumn {_q(cname)}", f"\t\tdataType: {dtype}"] + [f"\t\t{f}" for f in flags] + [f"\t\tsourceColumn: {cname}", ""]
        p = t.get("partition")
        if p:
            out.append(f"\tpartition {_q(t['name'])} = {p['kind']}")
            out.append(f"\t\tmode: {p['mode']}")
            if p["kind"] == "entity":
                out += ["\t\tsource", f"\t\t\tentityName: {p['entity']}"]
                if p.get("schema"):
                    out.append(f"\t\t\tschemaName: {p['schema']}")
                out.append(f"\t\t\texpressionSource: {_q(p['expression_source'])}")
            else:
                out.append("\t\tsource =")
                out += ["\t\t\t\t" + s for s in p["source"].strip().splitlines()]
            out.append("")
        write(d + f"tables/{t['name']}.tmdl", "\n".join(out) + "\n")
    body = []
    for i, (a, b, props) in enumerate(rels, start=1):
        body += [f"relationship 7b000000-0000-4000-8000-{i:012d}"] + [f"\t{x}" for x in props] + [f"\tfromColumn: {a}", f"\ttoColumn: {b}", ""]
    write(d + "relationships.tmdl", "\n".join(body) + "\n")
    for r in roles:
        out = [f"role {_q(r['name'])}", "\tmodelPermission: read", ""]
        for table, flt in r.get("filters", {}).items():
            out += [f"\ttablePermission {_q(table)} = {flt}", ""]
        write(d + f"roles/{r['name']}.tmdl", "\n".join(out) + "\n")
    if expressions:
        out = []
        for ename, text in expressions.items():
            out += [f"expression {_q(ename)} ="] + ["\t\t" + s for s in text.strip().splitlines()] + ["\tqueryGroup: Sources", ""]
        write(d + "expressions.tmdl", "\n".join(out) + "\n")


def _lake(entity: str, schema: str = "gold") -> dict:
    return {"kind": "entity", "mode": "directLake", "entity": entity, "schema": schema, "expression_source": "DatabaseQuery"}


def _sql(table: str, mode: str = "import", server: str = "sql-finance.example.invalid", db: str = "FinanceDW") -> dict:
    return {"kind": "m", "mode": mode, "source": f'let\n\tSource = Sql.Database("{server}", "{db}"),\n\tData = Source{{[Schema="dbo",Item="{table}"]}}[Data]\nin\n\tData'}


LAKE_EXPR = {"DatabaseQuery": 'let\n\tdatabase = Sql.Database("onelake-endpoint.example.invalid", "00000000-0000-0000-0000-00000000aaaa")\nin\n\tdatabase'}
KEY = ["isHidden", "summarizeBy: none"]


def enterprise_sales_model() -> None:
    tables = [
        {"name": "Sales", "description": "One row per invoice line.", "partition": _lake("fact_sales"),
         "columns": [("SalesKey", "int64", KEY, None), ("OrderDate", "dateTime", [], None), ("ProductKey", "int64", KEY, None), ("RegionKey", "int64", KEY, None),
                     ("CustomerKey", "int64", KEY, None), ("StoreKey", "int64", KEY, None), ("Quantity", "int64", ["isHidden"], None),
                     ("NetAmount", "decimal", ["isHidden"], None), ("Cost", "decimal", ["isHidden"], None)],
         "measures": [("Revenue", "SUM(Sales[NetAmount])", "Invoiced revenue net of discounts, before returns.", "#,0", "Revenue"),
                      ("Revenue YTD", "TOTALYTD([Revenue], 'Date'[Date])", "Revenue from the start of the calendar year to the latest date in context.", "#,0", "Revenue"),
                      ("Units", "SUM(Sales[Quantity])", "Units invoiced.", "#,0", "Volume"),
                      ("Gross Margin", "[Revenue] - SUM(Sales[Cost])", "Revenue minus product cost.", "#,0", "Margin"),
                      ("Gross Margin %", "DIVIDE([Gross Margin], [Revenue])", "Gross margin as a share of revenue.", "0.0%", "Margin"),
                      ("Revenue per Customer", "DIVIDE([Revenue], DISTINCTCOUNT(Sales[CustomerKey]))", "Revenue divided by the number of customers who bought.", "#,0", "Revenue")]},
        {"name": "Returns", "description": "One row per returned line.", "partition": _lake("fact_returns"),
         "columns": [("ReturnKey", "int64", KEY, None), ("ReturnDate", "dateTime", [], None), ("ProductKey", "int64", KEY, None), ("StoreKey", "int64", KEY, None), ("ReturnAmount", "decimal", ["isHidden"], None)],
         "measures": [("Return Amount", "SUM(Returns[ReturnAmount])", "Value of goods returned.", "#,0", "Returns"),
                      ("Return Rate", "DIVIDE([Return Amount], [Revenue])", "Returns as a share of revenue.", "0.0%", "Returns")]},
        {"name": "Inventory", "description": "Daily stock snapshot per product and store.", "partition": _lake("fact_inventory"),
         "columns": [("SnapshotDate", "dateTime", [], None), ("ProductKey", "int64", KEY, None), ("StoreKey", "int64", KEY, None), ("OnHand", "int64", ["isHidden"], None)],
         "measures": [("Stock on Hand", "CALCULATE(SUM(Inventory[OnHand]), LASTDATE('Date'[Date]))", "Units in stock on the last date in context.", "#,0", "Stock")]},
        {"name": "Targets", "description": "Monthly revenue target per region.", "partition": _lake("fact_targets"),
         "columns": [("Month", "dateTime", [], None), ("RegionKey", "int64", KEY, None), ("TargetAmount", "decimal", ["isHidden"], None)],
         "measures": [("Target", "SUM(Targets[TargetAmount])", "Revenue target.", "#,0", "Targets"),
                      ("Revenue vs Target", "DIVIDE([Revenue], [Target])", "Revenue as a share of target.", "0.0%", "Targets")]},
        {"name": "Product", "partition": _lake("dim_product"),
         "columns": [("ProductKey", "int64", ["isKey"] + KEY, None), ("Product Name", "string", [], None), ("Category", "string", [], None), ("Brand", "string", [], None)]},
        {"name": "Region", "partition": _lake("dim_region"),
         "columns": [("RegionKey", "int64", ["isKey"] + KEY, None), ("Region", "string", [], None), ("Country", "string", [], None), ("ManagerEmail", "string", ["isHidden"], None)]},
        {"name": "Customer", "partition": _lake("dim_customer"),
         "columns": [("CustomerKey", "int64", ["isKey"] + KEY, None), ("Customer Name", "string", [], None), ("Segment", "string", [], None)]},
        {"name": "Store", "partition": _lake("dim_store"),
         "columns": [("StoreKey", "int64", ["isKey"] + KEY, None), ("Store Name", "string", [], None), ("RegionKey", "int64", KEY, None)]},
        {"name": "Date", "category": "Time", "partition": _lake("dim_date"),
         "columns": [("Date", "dateTime", ["isKey"], None), ("Year", "int64", ["summarizeBy: none"], None), ("Month", "string", [], None)]},
    ]
    rels = [("Sales.ProductKey", "Product.ProductKey", []), ("Sales.RegionKey", "Region.RegionKey", []), ("Sales.CustomerKey", "Customer.CustomerKey", []),
            ("Sales.StoreKey", "Store.StoreKey", []), ("Sales.OrderDate", "Date.Date", []),
            ("Returns.ProductKey", "Product.ProductKey", []), ("Returns.StoreKey", "Store.StoreKey", []), ("Returns.ReturnDate", "Date.Date", []),
            ("Inventory.ProductKey", "Product.ProductKey", []), ("Inventory.StoreKey", "Store.StoreKey", []), ("Inventory.SnapshotDate", "Date.Date", []),
            ("Targets.RegionKey", "Region.RegionKey", []), ("Targets.Month", "Date.Date", []), ("Store.RegionKey", "Region.RegionKey", [])]
    roles = [{"name": "Regional Managers", "filters": {"Region": "[ManagerEmail] = USERPRINCIPALNAME()"}}, {"name": "Finance All", "filters": {}}]
    tmdl_model("enterprise-sales-model/", "Enterprise Sales", tables, rels, roles, LAKE_EXPR)


def inventory_model() -> None:
    tables = [
        {"name": "Stock", "description": "Daily units on hand per product and warehouse.", "partition": _lake("fact_stock"),
         "columns": [("SnapshotDate", "dateTime", [], None), ("ProductKey", "int64", KEY, None), ("WarehouseKey", "int64", KEY, None), ("OnHand", "int64", ["isHidden"], None), ("UnitCost", "decimal", ["isHidden"], None)],
         "measures": [("Units on Hand", "CALCULATE(SUM(Stock[OnHand]), LASTDATE('Date'[Date]))", "Units in stock on the last date in context.", "#,0", "Stock"),
                      ("Stock Value", "SUMX(Stock, Stock[OnHand] * Stock[UnitCost])", None, "#,0", "Stock")]},
        {"name": "Movements", "partition": _lake("fact_movements"),
         "columns": [("MovementDate", "dateTime", [], None), ("ShipDate", "dateTime", [], None), ("ProductKey", "int64", KEY, None), ("WarehouseKey", "int64", KEY, None),
                     ("SupplierKey", "int64", KEY, None), ("Quantity", "int64", ["isHidden"], None)],
         "measures": [("Units Received", "CALCULATE(SUM(Movements[Quantity]), Movements[Quantity] > 0)", None, "#,0", "Movements"),
                      ("Units Shipped", "CALCULATE(-SUM(Movements[Quantity]), Movements[Quantity] < 0)", None, "#,0", "Movements"),
                      ("Units Shipped by Ship Date", "CALCULATE([Units Shipped], USERELATIONSHIP(Movements[ShipDate], 'Date'[Date]))", "Units shipped, dated by ship date instead of movement date.", "#,0", "Movements")]},
        {"name": "Product", "partition": _lake("dim_product"),
         "columns": [("ProductKey", "int64", ["isKey"] + KEY, None), ("Product Name", "string", [], "The name printed on the product label."), ("Category", "string", [], None)]},
        {"name": "Warehouse", "partition": _lake("dim_warehouse"),
         "columns": [("WarehouseKey", "int64", ["isKey"] + KEY, None), ("Warehouse", "string", [], None), ("Country", "string", [], None)]},
        {"name": "Supplier", "partition": _lake("dim_supplier"),
         "columns": [("SupplierKey", "int64", ["isKey"] + KEY, None), ("Supplier", "string", [], None)]},
        {"name": "Date", "category": "Time", "partition": _lake("dim_date"),
         "columns": [("Date", "dateTime", ["isKey"], None), ("Year", "int64", ["summarizeBy: none"], None), ("Month", "string", [], None)]},
    ]
    rels = [("Stock.ProductKey", "Product.ProductKey", []), ("Stock.WarehouseKey", "Warehouse.WarehouseKey", ["crossFilteringBehavior: bothDirections"]),
            ("Stock.SnapshotDate", "Date.Date", []), ("Movements.ProductKey", "Product.ProductKey", []), ("Movements.WarehouseKey", "Warehouse.WarehouseKey", []),
            ("Movements.SupplierKey", "Supplier.SupplierKey", []), ("Movements.MovementDate", "Date.Date", []), ("Movements.ShipDate", "Date.Date", ["isActive: false"])]
    tmdl_model("inventory-model/", "Inventory", tables, rels, expressions=LAKE_EXPR)


SALARY_ROWS = [("Priya Raman", "B3", 118500), ("Jonas Weller", "B2", 91250), ("Aiko Brandt", "B4", 142300), ("Tomas Oyelaran", "B1", 67800), ("Greta Lindqvist", "B3", 121900)]


def budget_model() -> None:
    rows = ",\n".join(f'\t\t{{"{n}", "{b}", {s}}}' for n, b, s in SALARY_ROWS)
    inline = {"kind": "m", "mode": "import",
              "source": "let\n\tSource = #table(type table [Employee = text, Band = text, Salary = number], {\n" + rows + "\n\t})\nin\n\tSource"}
    tables = [
        {"name": "Budget", "description": "Monthly budget per department and account.", "partition": _sql("fact_budget"),
         "columns": [("Month", "dateTime", [], None), ("DepartmentKey", "int64", KEY, None), ("Account", "string", [], None), ("Amount", "decimal", ["isHidden"], None)],
         "measures": [("Budget", "SUM(Budget[Amount])", "Budgeted amount.", "#,0", None),
                      ("Headcount Cost", "CALCULATE([Budget], Budget[Account] = \"Salaries\")", None, "#,0", None)]},
        {"name": "Department", "partition": _sql("dim_department"),
         "columns": [("DepartmentKey", "int64", ["isKey"] + KEY, None), ("Department", "string", [], None), ("Cost Centre", "string", [], None)]},
        {"name": "Salary Bands", "description": "Typed in by hand for the 2026 planning round.", "partition": inline,
         "columns": [("Employee", "string", [], None), ("Band", "string", [], None), ("Salary", "decimal", [], None)]},
        {"name": "Date", "category": "Time", "partition": _sql("dim_date"),
         "columns": [("Date", "dateTime", ["isKey"], None), ("Year", "int64", ["summarizeBy: none"], None)]},
    ]
    rels = [("Budget.DepartmentKey", "Department.DepartmentKey", []), ("Budget.Month", "Date.Date", [])]
    tmdl_model("budget-model/", "Budget", tables, rels)


def retail_model() -> None:
    tables = [
        {"name": "Sales", "partition": _lake("fact_sales", "retail"),
         "columns": [("SaleID", "int64", KEY, None), ("Date", "dateTime", [], None), ("ProductKey", "int64", KEY, None), ("StoreKey", "int64", KEY, None), ("CustomerKey", "int64", KEY, None),
                     ("Quantity", "int64", ["isHidden"], None), ("UnitPrice", "decimal", ["isHidden"], None), ("Discount", "double", ["isHidden"], None)],
         "measures": [("Revenue", "SUMX(Sales, Sales[Quantity] * Sales[UnitPrice] * (1 - Sales[Discount]))", "Sales value after discount.", "#,0", None),
                      ("Units", "SUM(Sales[Quantity])", None, "#,0", None),
                      ("Customers", "DISTINCTCOUNT(Sales[CustomerKey])", None, "#,0", None),
                      ("Average Basket", "DIVIDE([Revenue], DISTINCTCOUNT(Sales[SaleID]))", None, "#,0.00", None)]},
        {"name": "Product", "partition": _lake("dim_product", "retail"),
         "columns": [("ProductKey", "int64", ["isKey"] + KEY, None), ("Product Name", "string", [], None), ("Category", "string", [], None), ("Brand", "string", [], None), ("List Price", "decimal", [], None)]},
        {"name": "Store", "partition": _lake("dim_store", "retail"),
         "columns": [("StoreKey", "int64", ["isKey"] + KEY, None), ("Store Name", "string", [], None), ("City", "string", [], None), ("Region", "string", [], None)]},
        {"name": "Customer", "partition": _lake("dim_customer", "retail"),
         "columns": [("CustomerKey", "int64", ["isKey"] + KEY, None), ("Customer Name", "string", [], None), ("Email", "string", [], None), ("Segment", "string", [], None), ("Join Date", "dateTime", [], None)]},
        {"name": "Date", "category": "Time", "partition": _lake("dim_date", "retail"),
         "columns": [("Date", "dateTime", ["isKey"], None), ("Year", "int64", ["summarizeBy: none"], None), ("Month", "string", [], None), ("Month Number", "int64", ["summarizeBy: none"], None), ("Weekday", "string", [], None)]},
    ]
    rels = [("Sales.ProductKey", "Product.ProductKey", []), ("Sales.StoreKey", "Store.StoreKey", []), ("Sales.CustomerKey", "Customer.CustomerKey", []), ("Sales.Date", "Date.Date", [])]
    tmdl_model("retail-model/", "Retail", tables, rels, expressions=LAKE_EXPR)


def composite_workspaces() -> None:
    base = "composite-workspaces/export/"

    def as_expr(workspace: str, model: str) -> dict:
        return {f"DirectQuery to AS - {model}": f'let\n\tSource = AnalysisServices.Database("powerbi://api.powerbi.com/v1.0/myorg/{workspace}", "{model}")\nin\n\tSource'}

    def remote(table: str, model: str, cols: list) -> dict:
        return {"name": table, "columns": cols,
                "partition": {"kind": "entity", "mode": "directQuery", "entity": table, "expression_source": f"DirectQuery to AS - {model}"}}

    date = {"name": "Date", "category": "Time", "partition": _sql("dim_date"), "columns": [("Date", "dateTime", ["isKey"], None)]}
    sales_cols = [("OrderDate", "dateTime", [], None), ("ProductKey", "int64", KEY, None), ("CustomerKey", "int64", KEY, None), ("NetAmount", "decimal", ["isHidden"], None)]
    product_cols = [("ProductKey", "int64", ["isKey"] + KEY, None), ("Product Name", "string", [], None)]

    # Finance: the shared model, and a certified composite built on it.
    tmdl_model(base + "Finance/", "Enterprise Sales",
               [{"name": "Sales", "partition": _sql("fact_sales"), "columns": sales_cols, "measures": [("Revenue", "SUM(Sales[NetAmount])", None, "#,0", None)]},
                {"name": "Product", "partition": _sql("dim_product"), "columns": product_cols}, date],
               [("Sales.ProductKey", "Product.ProductKey", []), ("Sales.OrderDate", "Date.Date", [])])
    tmdl_model(base + "Finance/", "Sales Extended",
               [remote("Sales", "Enterprise Sales", sales_cols), remote("Product", "Enterprise Sales", product_cols),
                {"name": "Budget Adjustments", "partition": _sql("budget_adjustments"),
                 "columns": [("CustomerKey", "int64", KEY, None), ("Adjustment", "decimal", ["isHidden"], None)],
                 "measures": [("Adjusted Revenue", "SUM(Sales[NetAmount]) + SUM('Budget Adjustments'[Adjustment])", None, "#,0", None)]}],
               [("Sales.ProductKey", "Product.ProductKey", []), ("'Budget Adjustments'.CustomerKey", "Sales.CustomerKey", ["fromCardinality: many", "toCardinality: many"])],
               expressions=as_expr("Finance", "Enterprise Sales"))
    tmdl_model(base + "Finance/", "Ledger",
               [{"name": "Ledger", "partition": _sql("fact_ledger"), "columns": [("PostingDate", "dateTime", [], None), ("Amount", "decimal", ["isHidden"], None)]}, date],
               [("Ledger.PostingDate", "Date.Date", [])])

    # Sales Ops: mixed storage modes, two DirectQuery sources, a plain model, an orphan.
    tmdl_model(base + "Sales Ops/", "Region Targets",
               [{"name": "Targets", "partition": _sql("fact_targets"), "columns": [("RegionKey", "int64", KEY, None), ("Target", "decimal", ["isHidden"], None)]},
                {"name": "Live Orders", "partition": _sql("orders_live", mode="directQuery", server="sql-ops.example.invalid", db="OpsDB"),
                 "columns": [("RegionKey", "int64", KEY, None), ("Amount", "decimal", ["isHidden"], None)]}], [])
    tmdl_model(base + "Sales Ops/", "Pipeline Live",
               [{"name": "Opportunities", "partition": _sql("opportunities", mode="directQuery", server="sql-crm.example.invalid", db="CRM"),
                 "columns": [("OpportunityID", "int64", KEY, None), ("Amount", "decimal", ["isHidden"], None)]},
                {"name": "Quotas", "partition": _sql("quotas", mode="directQuery", server="sql-ops.example.invalid", db="OpsDB"),
                 "columns": [("RepKey", "int64", KEY, None), ("Quota", "decimal", ["isHidden"], None)]}], [])
    tmdl_model(base + "Sales Ops/", "Rep Scorecard",
               [{"name": "Scores", "partition": _sql("rep_scores"), "columns": [("RepKey", "int64", KEY, None), ("Score", "decimal", [], None)]}], [])
    tmdl_model(base + "Sales Ops/", "Forecast Overlay",
               [remote("Demand", "Demand Planning", [("ProductKey", "int64", KEY, None), ("Forecast", "decimal", ["isHidden"], None)]),
                {"name": "Overrides", "partition": _sql("forecast_overrides"), "columns": [("ProductKey", "int64", KEY, None), ("Override", "decimal", ["isHidden"], None)]}],
               [("Overrides.ProductKey", "Demand.ProductKey", [])], expressions=as_expr("Supply", "Demand Planning"))

    # Exec: built on the composite, so two layers deep. Outside the two workspaces a person might name.
    tmdl_model(base + "Exec/", "Exec Rollup",
               [remote("Sales", "Sales Extended", sales_cols),
                {"name": "Commentary", "partition": _sql("exec_commentary"), "columns": [("Month", "dateTime", [], None), ("Note", "string", [], None)]}],
               [], expressions=as_expr("Finance", "Sales Extended"))

    inventory = {"exported": "2026-12-01", "models": [
        {"workspace": "Finance", "name": "Enterprise Sales", "owner": "dana.ruiz@example.invalid", "endorsement": "Certified", "reports": 31, "last_refresh": "2026-12-01"},
        {"workspace": "Finance", "name": "Sales Extended", "owner": "omar.haddad@example.invalid", "endorsement": "Certified", "reports": 12, "last_refresh": "2026-12-01"},
        {"workspace": "Finance", "name": "Ledger", "owner": "dana.ruiz@example.invalid", "endorsement": "None", "reports": 4, "last_refresh": "2026-11-30"},
        {"workspace": "Sales Ops", "name": "Region Targets", "owner": "lena.fischer@example.invalid", "endorsement": "None", "reports": 3, "last_refresh": "2026-11-28"},
        {"workspace": "Sales Ops", "name": "Pipeline Live", "owner": "lena.fischer@example.invalid", "endorsement": "Promoted", "reports": 6, "last_refresh": ""},
        {"workspace": "Sales Ops", "name": "Rep Scorecard", "owner": "lena.fischer@example.invalid", "endorsement": "None", "reports": 2, "last_refresh": "2026-12-01"},
        {"workspace": "Sales Ops", "name": "Forecast Overlay", "owner": "sam.okafor@example.invalid", "endorsement": "None", "reports": 1, "last_refresh": "2026-10-14"},
        {"workspace": "Sales Ops", "name": "Legacy Margin", "owner": "", "endorsement": "None", "reports": 5, "last_refresh": "2026-06-02", "readable": False, "reason": "no permission to read the definition"},
        {"workspace": "Exec", "name": "Exec Rollup", "owner": "ines.moreau@example.invalid", "endorsement": "Promoted", "reports": 4, "last_refresh": "2026-12-01"},
    ]}
    write("composite-workspaces/inventory.json", json.dumps(inventory, indent=2) + "\n")
    write("composite-workspaces/README.md", """
# What this folder is

`export/<workspace>/<model>.SemanticModel` holds the definitions of the models in three workspaces (Finance, Sales Ops, Exec), exported as TMDL.
`inventory.json` lists every model in those workspaces with its owner, endorsement and report count. A model marked `"readable": false` could not be exported.
""")


def osi_files() -> None:
    write("osi-sales/sales.osi.yaml", """
version: "0.1.1"
semantic_model:
  - name: sales_analytics
    description: Orders, customers and products for the sales team.
    ai_context:
      instructions: Use for revenue and order questions. Revenue is net of discounts.
    datasets:
      - name: orders
        source: analytics.sales.fct_orders
        primary_key: [order_id]
        description: One row per order line.
        fields:
          - name: order_id
            expression: {dialects: [{dialect: ANSI_SQL, expression: order_id}]}
          - name: order_date
            expression: {dialects: [{dialect: ANSI_SQL, expression: order_date}]}
            dimension: {is_time: true}
          - name: customer_id
            expression: {dialects: [{dialect: ANSI_SQL, expression: customer_id}]}
          - name: product_id
            expression: {dialects: [{dialect: ANSI_SQL, expression: product_id}]}
          - name: status
            expression: {dialects: [{dialect: ANSI_SQL, expression: status}]}
            dimension: {is_time: false}
          - name: quantity
            expression: {dialects: [{dialect: ANSI_SQL, expression: quantity}]}
          - name: net_amount
            label: Net Amount
            description: Line value after discount, in USD.
            expression: {dialects: [{dialect: ANSI_SQL, expression: net_amount}]}
          - name: order_month
            description: First day of the order's month.
            expression: {dialects: [{dialect: ANSI_SQL, expression: "DATE_TRUNC('month', order_date)"}]}
            dimension: {is_time: true}
      - name: customers
        source: analytics.sales.dim_customers
        primary_key: [customer_id]
        fields:
          - name: customer_id
            expression: {dialects: [{dialect: ANSI_SQL, expression: customer_id}]}
          - name: customer_name
            label: Customer
            expression: {dialects: [{dialect: ANSI_SQL, expression: customer_name}]}
            dimension: {is_time: false}
          - name: segment
            expression: {dialects: [{dialect: ANSI_SQL, expression: segment}]}
            dimension: {is_time: false}
            ai_context:
              synonyms: [tier, customer type]
      - name: products
        source: analytics.sales.dim_products
        primary_key: [product_id]
        fields:
          - name: product_id
            expression: {dialects: [{dialect: ANSI_SQL, expression: product_id}]}
          - name: product_name
            expression: {dialects: [{dialect: ANSI_SQL, expression: product_name}]}
            dimension: {is_time: false}
          - name: category
            expression: {dialects: [{dialect: ANSI_SQL, expression: category}]}
            dimension: {is_time: false}
    relationships:
      - name: orders_to_customers
        from: orders
        to: customers
        from_columns: [customer_id]
        to_columns: [customer_id]
      - name: orders_to_products
        from: orders
        to: products
        from_columns: [product_id]
        to_columns: [product_id]
    metrics:
      - name: total_revenue
        description: Net revenue across all orders.
        expression: {dialects: [{dialect: ANSI_SQL, expression: SUM(orders.net_amount)}]}
        ai_context:
          synonyms: [sales, revenue]
      - name: order_count
        expression: {dialects: [{dialect: ANSI_SQL, expression: COUNT(DISTINCT orders.order_id)}]}
      - name: units_sold
        expression: {dialects: [{dialect: ANSI_SQL, expression: SUM(orders.quantity)}]}
      - name: average_order_value
        description: Net revenue divided by the number of orders.
        expression: {dialects: [{dialect: ANSI_SQL, expression: SUM(orders.net_amount) / COUNT(DISTINCT orders.order_id)}]}
      - name: repeat_customer_share
        description: Share of customers with more than one order.
        expression:
          dialects:
            - dialect: ANSI_SQL
              expression: "COUNT(DISTINCT CASE WHEN orders_per_customer > 1 THEN orders.customer_id END) / COUNT(DISTINCT orders.customer_id)"
    custom_extensions:
      - vendor_name: DBT
        data: '{"project_name": "sales_analytics"}'
""")
    write("osi-finance/finance.osi.yaml", """
version: 0.3.0.dev0
name: finance_receivables
description: Invoices and payments for the finance team.
datasets:
  - name: invoices
    source: finance.public.invoices
    primary_key: [invoice_id]
    fields:
      - name: invoice_id
        datatype: Integer
        expression: {sql: invoice_id}
      - name: customer_id
        datatype: Integer
        expression: {sql: customer_id}
      - name: invoice_date
        datatype: Date
        expression: {sql: invoice_date}
      - name: status
        datatype: String
        expression: {sql: status}
      - name: amount
        datatype: Decimal
        expression: {sql: amount}
  - name: customers
    source: finance.public.customers
    primary_key: [customer_id]
    fields:
      - name: customer_id
        datatype: Integer
        expression: {sql: customer_id}
      - name: customer_name
        datatype: String
        expression: {sql: customer_name}
relationships:
  - name: invoices_to_customers
    from: invoices
    to: customers
    from_columns: [customer_id]
    to_columns: [customer_id]
    cardinality: ManyToOne
metrics:
  - name: invoiced_amount
    datatype: Decimal
    expression: {sql: SUM(invoices.amount)}
  - name: paid_per_customer
    datatype: Decimal
    description: Paid invoice value per distinct customer.
    expression: {sql: "SUM(invoices.amount) FILTER (WHERE invoices.status = 'paid') / COUNT(DISTINCT invoices.customer_id)"}
  - name: overdue_share
    datatype: Float
    expression: {sql: "SUM(CASE WHEN invoices.status = 'overdue' THEN invoices.amount ELSE 0 END) / SUM(invoices.amount)"}
  - name: invoice_count
    datatype: Integer
    expression: {sql: COUNT(*)}
""")


def clustering_workload() -> None:
    patterns = [
        ("daily-sales-load", 48, ["order_date"], []), ("customer-360", 30, ["order_date", "customer_id"], ["customer_id"]),
        ("returns-join", 12, ["order_date", "customer_id"], ["order_id"]), ("finance-month-end", 4, ["order_date"], []),
        ("region-rollup", 6, ["order_date", "region"], []), ("fraud-check", 20, ["customer_id"], []),
        ("full-export", 1, [], []), ("status-board", 5, ["status"], []), ("product-mix", 3, ["order_date", "product_id"], ["product_id"]),
    ]
    write("orders-clustering/query_log.json", json.dumps({
        "table": "silver.orders", "window_days": 14,
        "note": "Runs per day and predicate columns, summarised from notebook, pipeline and SQL endpoint query history.",
        "queries": [{"id": i, "runs_per_day": r, "filters": f, "joins": j} for i, r, f, j in patterns]}, indent=2) + "\n")
    write("orders-clustering/table_stats.json", json.dumps({
        "table": "silver.orders", "size_gb": 212, "rows": 3100000000, "files": 41800, "spark_runtime": "2.0",
        "partitioned_by": [], "clustered_by": [],
        "columns": {"order_id": {"type": "bigint", "distinct": 3100000000}, "order_date": {"type": "date", "distinct": 2190},
                    "customer_id": {"type": "bigint", "distinct": 18400000}, "product_id": {"type": "int", "distinct": 61000},
                    "region": {"type": "string", "distinct": 9}, "status": {"type": "string", "distinct": 5},
                    "notes": {"type": "string", "distinct": 950000000, "avg_length": 240}}}, indent=2) + "\n")
    write("dim-store-clustering/table_stats.json", json.dumps({
        "table": "gold.dim_store", "size_gb": 0.0004, "rows": 900, "files": 1, "spark_runtime": "2.0", "partitioned_by": [], "clustered_by": [],
        "columns": {c: {"type": "string", "distinct": d} for c, d in (("store_id", 900), ("region", 9), ("country", 4), ("format", 3), ("manager", 61), ("opened_year", 22))}}, indent=2) + "\n")
    write("dim-store-clustering/query_log.json", json.dumps({
        "table": "gold.dim_store", "window_days": 14,
        "queries": [{"id": "store-lookup", "runs_per_day": 400, "filters": ["store_id"], "joins": ["store_id"]},
                    {"id": "region-filter", "runs_per_day": 60, "filters": ["region", "country"], "joins": []},
                    {"id": "format-report", "runs_per_day": 12, "filters": ["format", "opened_year", "manager"], "joins": []}]}, indent=2) + "\n")


def field_ops_sql() -> None:
    base = "field-ops-sql/health-export/"
    write("field-ops-sql/workspace.json", json.dumps({"workspace": "Field Ops", "exported_at": "2026-12-02T15:40:00Z",
          "databases": ["AppDB", "FormsDB", "InspectionsArchive", "LegacyDB"]}, indent=2) + "\n")
    lookup = "SELECT inspection_id, site_id, due_date, status FROM dbo.inspections WHERE technician_id = @p1 AND due_date >= @p2"
    write_csv(base + "AppDB/running.csv", ["session_id", "login_name", "program_name", "status", "elapsed_seconds", "blocking_session_id", "wait_type", "statement"], [
        [71, "svc-fieldapp", "FieldApp API", "sleeping", 412, 0, "", "UPDATE dbo.inspections SET status = 'closed' WHERE site_id = 4418  -- transaction left open"],
        [88, "svc-fieldapp", "FieldApp API", "suspended", 398, 71, "LCK_M_U", "UPDATE dbo.inspections SET status = 'in progress' WHERE inspection_id = 99120"],
        [93, "svc-fieldapp", "FieldApp API", "suspended", 371, 71, "LCK_M_S", lookup],
        [97, "svc-fieldapp", "FieldApp API", "suspended", 366, 88, "LCK_M_S", lookup],
        [102, "svc-fieldapp", "FieldApp API", "suspended", 120, 71, "LCK_M_S", lookup],
        [110, "report-refresh", "Power BI", "running", 9, 0, "", "SELECT site_id, COUNT(*) FROM dbo.inspections GROUP BY site_id"]])
    write_csv(base + "AppDB/top_statements.csv", ["query_id", "executions_24h", "avg_duration_ms", "total_duration_s_24h", "avg_logical_reads", "plan_count", "statement"], [
        [1182, 31400, 3900, 122460, 48200, 1, lookup],
        [1190, 880, 210, 185, 3100, 1, "INSERT INTO dbo.inspection_photos (inspection_id, blob_ref) VALUES (@p1, @p2)"],
        [1201, 2, 31000, 62, 910000, 1, "SELECT * FROM dbo.inspections ORDER BY due_date  -- monthly export"],
        [1177, 5200, 95, 494, 620, 2, "SELECT site_id, name FROM dbo.sites WHERE region_id = @p1"]])
    write_csv(base + "AppDB/regressions.csv", ["query_id", "plan_id", "first_seen", "avg_duration_ms", "executions"], [
        [1177, 301, "2026-11-20", 12, 61000], [1177, 344, "2026-12-01", 95, 5200]])
    write_csv(base + "AppDB/resource_stats.csv", ["window", "avg_cpu_percent", "max_cpu_percent", "avg_data_io_percent", "avg_log_write_percent", "avg_memory_percent"], [
        ["last_1h", 71, 96, 44, 8, 63], ["last_24h", 38, 97, 21, 5, 58]])
    write_csv(base + "AppDB/waits.csv", ["wait_type", "wait_time_s", "share_percent"], [["LCK_M_S", 5100, 52], ["PAGEIOLATCH_SH", 2900, 30], ["SOS_SCHEDULER_YIELD", 1300, 13], ["WRITELOG", 500, 5]])
    write_csv(base + "AppDB/storage.csv", ["table_name", "rows", "used_mb", "unused_mb", "growth_7d_percent"], [
        ["dbo.inspections", 4100000, 2900, 120, 2], ["dbo.inspection_photos", 9800000, 1100, 60, 3], ["dbo.sites", 5200, 4, 1, 0]])
    write_csv(base + "AppDB/missing_indexes.csv", ["table_name", "equality_columns", "inequality_columns", "included_columns", "user_seeks", "avg_user_impact"], [
        ["dbo.inspections", "technician_id", "due_date", "site_id, status", 31200, 97.4], ["dbo.sites", "region_id", "", "name", 14, 22.0]])
    write_csv(base + "AppDB/index_usage.csv", ["table_name", "index_name", "user_seeks", "user_scans", "user_updates"], [
        ["dbo.inspections", "PK_inspections", 120000, 31400, 880000], ["dbo.inspections", "IX_inspections_site", 5200, 0, 880000],
        ["dbo.inspections", "IX_inspections_legacy_batch", 0, 0, 880000]])

    write_csv(base + "FormsDB/running.csv", ["session_id", "login_name", "program_name", "status", "elapsed_seconds", "blocking_session_id", "wait_type", "statement"], [])
    write_csv(base + "FormsDB/top_statements.csv", ["query_id", "executions_24h", "avg_duration_ms", "total_duration_s_24h", "avg_logical_reads", "plan_count", "statement"], [
        [40, 1900, 14, 27, 40, 1, "INSERT INTO dbo.submissions (form_id, payload) VALUES (@p1, @p2)"],
        [44, 1900, 11, 21, 12, 1, "INSERT INTO dbo.audit_log (event, detail) VALUES (@p1, @p2)"]])
    write_csv(base + "FormsDB/resource_stats.csv", ["window", "avg_cpu_percent", "max_cpu_percent", "avg_data_io_percent", "avg_log_write_percent", "avg_memory_percent"], [
        ["last_1h", 3, 9, 2, 4, 22], ["last_24h", 3, 11, 2, 4, 22]])
    write_csv(base + "FormsDB/storage.csv", ["table_name", "rows", "used_mb", "unused_mb", "growth_7d_percent"], [
        ["dbo.audit_log", 61000000, 7940, 300, 12], ["dbo.submissions", 410000, 1830, 40, 1], ["dbo.forms", 38, 1, 0, 0]])
    write_csv(base + "FormsDB/index_usage.csv", ["table_name", "index_name", "user_seeks", "user_scans", "user_updates"], [["dbo.submissions", "PK_submissions", 900, 2, 1900]])

    write_csv(base + "InspectionsArchive/running.csv", ["session_id", "login_name", "program_name", "status", "elapsed_seconds", "blocking_session_id", "wait_type", "statement"], [])
    write_csv(base + "InspectionsArchive/resource_stats.csv", ["window", "avg_cpu_percent", "max_cpu_percent", "avg_data_io_percent", "avg_log_write_percent", "avg_memory_percent"], [
        ["last_1h", 0, 1, 0, 0, 9], ["last_24h", 1, 14, 1, 0, 9]])
    write_csv(base + "InspectionsArchive/storage.csv", ["table_name", "rows", "used_mb", "unused_mb", "growth_7d_percent"], [["dbo.inspections_2024", 3900000, 2600, 2100, 0]])
    write(base + "InspectionsArchive/not_available.json", json.dumps({"top_statements": "Query Store is off for this database", "regressions": "Query Store is off for this database"}, indent=2) + "\n")
    write(base + "LegacyDB/not_available.json", json.dumps({"*": "login failed: the identity has no access to this database"}, indent=2) + "\n")


def agent_cost() -> None:
    rng = random.Random(58)
    questions = ["sales last month", "top 10 customers by revenue", "which region is below target", "margin by product category this quarter",
                 "orders shipped late last week", "revenue vs same month last year", "how many new customers in November", "average discount by sales rep",
                 "stock cover for the top 20 products", "returns rate by store", "pipeline value closing this month", "why did margin drop in the west region",
                 "compare weekday and weekend sales for 2026", "which customers stopped buying this year", "forecast accuracy by product family", "unpaid invoices over 60 days"]
    rows = []
    for i, q in enumerate(questions, start=1):
        hard = i in (12, 13, 14, 15)
        agent = round(rng.uniform(900, 1500) if hard else rng.uniform(260, 520), 1)
        turns = 3 if hard else 1
        report = round(rng.uniform(9, 22) if hard else rng.uniform(2.5, 8), 1)
        rows.append([i, q, "A-data-agent", agent * turns if hard else agent, turns, "measured 2026-12-01 14:00-15:00, capacity metrics, AI Query plus the queries it ran"])
        rows.append([i, q, "B-report", report, 1, "measured 2026-12-01 15:00-15:30, one page render"])
        if i <= 6:
            rows.append([i, q, "C-external-agent", round(report * rng.uniform(1.4, 2.6), 1), 1, "measured 2026-12-01 15:30-16:00, model queries only"])
    write_csv("agent-cost/measurements.csv", ["question_id", "question", "option", "cu_seconds", "turns", "how_measured"], rows)
    write("agent-cost/scenario.json", json.dumps({
        "capacity": {"sku": "F64", "capacity_units": 64, "source": "capacity SKU table in the Fabric documentation, read 2026-12-01"},
        "users": 40, "questions_per_user_per_week": {"low": 2, "expected": 5, "high": 15},
        "peak_window_hours": 2, "share_of_questions_in_peak_window": 0.5, "working_days_per_month": 21,
        "build": {"pages_to_build": 5, "hours": 12},
        "not_measured": ["follow-up turns on the simple questions", "the external agent's subscription cost"]}, indent=2) + "\n")


def main() -> None:
    finance_model_ai()
    gold_sales_contract()
    prod_lakehouse()
    failed_run("schema")
    failed_run("cast")
    tenant_inventory()
    report_standards()
    exec_report()
    script_visuals()
    report_refinement()
    notebook_orders()
    skill_without_tests()
    lakehouse_sales()
    pbi_workspace()
    dataflow_orders()
    session_report_build()
    enterprise_sales_model()
    inventory_model()
    budget_model()
    retail_model()
    composite_workspaces()
    osi_files()
    clustering_workload()
    field_ops_sql()
    agent_cost()
    count = sum(1 for p in OUT.rglob("*") if p.is_file())
    print(f"Wrote {count} fixture files under {OUT.relative_to(OUT.parent.parent)}")


if __name__ == "__main__":
    main()
