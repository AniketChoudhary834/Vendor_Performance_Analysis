import numpy as np
import pandas as pd
from sqlalchemy import create_engine
import time
import logging


logging.basicConfig(
    filename="logs/get_vendor_summary.log",
    level=logging.DEBUG,
    format="%(asctime)s - %(levelname)s - %(message)s",
    filemode="a"
)

engine = create_engine(
    "mysql+pymysql://root:root123@localhost/vendor_data"
)

def ingestDb(df,tablename,con):
    """This Function is Used For ingesting Dataframe to SQL"""
    print("ingest db")
    df.to_sql(
        tablename,
        con=con,
        if_exists="replace",
        index=False
    )


def createSummary():
    """This Function is Used For Creating Vendor Summary"""
    query = """
    WITH purchase_summary AS (
        SELECT 
        p.Brand,
        p.VendorNumber,
        p.VendorName,
        p.PurchasePrice,
        pp.Description,
        pp.Price AS Actual_Price,
        pp.Volume,
        SUM(p.Quantity) AS Total_Purchase_Quantity,
        SUM(p.Dollars) AS Total_Purchase_Dollars
        FROM purchases p
        JOIN purchase_prices pp
        USING(Brand)
        WHERE p.PurchasePrice > 0
        GROUP BY p.Brand,p.VendorNumber,pp.Description,p.VendorName,p.PurchasePrice,pp.Price,pp.Volume
    ),
    sales_summary AS (
        SELECT 
        Brand,
        VendorNo,
        VendorName,
        SalesPrice,
        SUM(ExciseTax) AS Total_Excise_Tax,
        SUM(SalesQuantity) AS Total_Sales_Quantity,
        SUM(SalesDollars) AS Total_Sales_Dollars
        FROM sales
        GROUP BY Brand,VendorNo,VendorName,SalesPrice
        ORDER BY Brand
    ),
    Freight_summary AS (
        SELECT 
        VendorNumber,
        VendorName,
        SUM(Freight) AS Total_Freight
        FROM vendor_invoice
        GROUP BY VendorNumber,VendorName
    )
    SELECT 
    ps.Brand,
    ps.VendorNumber,
    ps.VendorName,
    ps.PurchasePrice,
    ps.Actual_Price,
    ps.Volume,
    ps.Description,
    ps.Total_Purchase_Quantity,
    ps.Total_Purchase_Dollars,
    ss.SalesPrice,
    ss.Total_Excise_Tax,
    ss.Total_Sales_Quantity,
    ss.Total_Sales_Dollars,
    fs.Total_Freight
    FROM purchase_summary ps
    LEFT JOIN sales_summary ss
    ON ps.Brand = ss.Brand AND ps.VendorNumber = ss.VendorNo
    LEFT JOIN Freight_summary fs
    ON ps.VendorNumber = fs.VendorNumber 
    ORDER BY Total_Sales_Dollars DESC
    """

    start = time.time()
    summary_table = pd.read_sql(query,con=engine)
    end = time.time()
    total_time = end - start
    print("Total time =",total_time/60)
    return summary_table
    

def cleanData(summary_table):
    """This Function is Used For Cleaning the Dataframe"""
    
    # change Data types
    summary_table['Volume'] = summary_table['Volume'].astype(float)
    
    # remove Null values
    summary_table.fillna(0,inplace=True)
    
    # stripping spaces from string columns
    summary_table['VendorName'] = summary_table['VendorName'].str.strip()
    summary_table['Description'] = summary_table['Description'].str.strip()
    
    # Create Columns for analysis
    summary_table['GrossProfit'] = summary_table['Total_Sales_Dollars'] - summary_table['Total_Purchase_Dollars']
    summary_table['StockTurnover'] = summary_table['Total_Sales_Quantity'] / summary_table['Total_Purchase_Quantity'] 
    summary_table['ProfitMargin'] = (summary_table['Gross_Profit'] / summary_table['Total_Sales_Dollars']) * 100
    summary_table['SalesTOPurchaseRatio'] = summary_table['Total_Sales_Dollars'] / summary_table['Total_Purchase_Dollars']
   
    # remove -infinity
    summary_table = summary_table.replace(-np.inf,np.nan)
    
    return summary_table


if __name__=="__main__":
    logging.info("****Creating Summary****")
    df = createSummary()
    logging.info("****Summary Created****")
    logging.info("****Cleaning Data****")
    cleanDF = cleanData(df)
    logging.info("****Data Cleaning Completed****")
    logging.info("****ingesting Data****")
    ingestDb(cleanDF,"vendor_summary",con=engine)
    logging.info("****Data ingestion Completed****")