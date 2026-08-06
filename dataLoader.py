import pandas as pd
from sqlalchemy import create_engine
import os
import time
import logging

logging.basicConfig(
    filename="dataLoader.log",
    level=logging.DEBUG
)

userName = "root"
password = "root123"
host = "localhost"
database = "pandas_database"
folder = "data"


engine = create_engine(
    f"mysql+pymysql://{userName}:{password}@{host}/{database}"
)


def ingestDb(df,tablename,con):
    print("ingest db")
    # df.to_sql(
    #     tablename,
    #     con=engine,
    #     if_exists="replace",
    #     index=False
    # )
    

def load_Data():
    for filename in os.listdir(folder):
        start = time.time()
        if ".csv" in filename:
            logging.info(f"*****Inserting {filename} to database*****")
            df = pd.read_csv(folder+"/"+filename)
            logging.info(f"shape = {df.shape}")
            logging.info(df.head())
            ingestDb(df,filename[:-4],con=engine)
            
        end = time.time()
        total_time = end - start
        logging.info(f"Total Time = {total_time}")
        logging.info(f"*****{filename} inserted to database*****")


if __name__ == "__main__":
    print("******* Script Started ********")
    load_Data()