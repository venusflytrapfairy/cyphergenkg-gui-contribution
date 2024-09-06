from neo4j import GraphDatabase
import argparse



parser = argparse.ArgumentParser()
parser.add_argument("--file_name", type=str)
args = parser.parse_args()

uri = "neo4j://localhost:7687"  # Replace with your Neo4j instance URI
username = "neo4j"  # Replace with your Neo4j username
password = "password"  # Replace with your Neo4j password

driver = GraphDatabase.driver(uri, auth=(username, password))


def load_data(driver, file_name):
    query = f"""
    CALL apoc.periodic.iterate(
    "LOAD CSV WITH HEADERS FROM 'file:///{file_name}' AS row RETURN row",
    "CALL apoc.merge.node([row.x_type], {{name: row.x_name}}) YIELD node as a
     CALL apoc.merge.node([row.y_type], {{name: row.y_name}}) YIELD node as b
     CALL apoc.merge.relationship(a, trim(row.relation), {{}}, {{}}, b) YIELD rel
     RETURN count(*)",
    {{batchSize: 500, iterateList: false, parallel: false}}
     )
"""
    with driver.session() as session:
        session.run(query)


load_data(driver, args.file_name)
driver.close()