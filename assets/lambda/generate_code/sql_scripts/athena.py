"""
Modules for interaction with Amazon Athena
"""

import re
from time import sleep

import boto3


class AthenaDatabase:
    """Execution wrapper around Amazon Athena"""

    def __init__(self, output_location, region_name):
        print(output_location, region_name)
        self.engine_name = "Amazon Athena"
        self.athena_client = boto3.client(
            "athena", region_name=region_name
        )  # Athena resources have been created in us-east-1
        self.output_location = output_location

    def send_query(self, query):
        try:
            query = re.sub(" +", " ", query)
            # query = query.replace("WHERE cast(date_parse(date,'%Y-%m-%d') as date) = current_date", "")
            response = self.athena_client.start_query_execution(
                QueryString=query,
                ResultConfiguration={"OutputLocation": self.output_location},
            )
            return response["QueryExecutionId"]
        except Exception:
            print(Exception)
            print(f"For query: {query}")
            return None

    def get_query_results(self, execution_id):
        response = self.athena_client.get_query_results(QueryExecutionId=execution_id)
        return response["ResultSet"]["Rows"]

    def execute_sql(self, sql_statement, sleep_time=0.1):
        """Athena calls are async.
        Wait sleep_time seconds before retrieving the result"""
        cid = self.send_query(sql_statement)
        print(cid)
        if cid is None:
            return None

        status = self.athena_client.get_query_execution(QueryExecutionId=cid)["QueryExecution"]["Status"]["State"]
        while status in ["QUEUED", "RUNNING"]:
            sleep(sleep_time)
            status = self.athena_client.get_query_execution(QueryExecutionId=cid)["QueryExecution"]["Status"]["State"]

        if status == "FAILED":
            return None

        return self.get_query_results(cid)
