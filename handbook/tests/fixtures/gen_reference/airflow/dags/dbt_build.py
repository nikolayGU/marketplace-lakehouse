from airflow.sdk import Asset, dag

SILVER_ASSET_NAME = "lake.silver"


@dag(schedule=[Asset(SILVER_ASSET_NAME)])
def dbt_build():
    pass
