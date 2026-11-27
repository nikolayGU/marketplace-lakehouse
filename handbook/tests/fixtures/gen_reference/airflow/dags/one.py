"""one: first paragraph
continues here.

Second paragraph is not shown.
"""

from airflow.sdk import Asset, dag

NAME = "lake.silver"


@dag(schedule="*/5 * * * *", is_paused_upon_creation=True)
def one_dag():
    pass


@dag(schedule=[Asset(NAME)])
def second():
    pass


@dag(schedule=None, is_paused_upon_creation=False)
def third():
    pass
