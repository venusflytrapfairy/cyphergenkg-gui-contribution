from neo4j import GraphDatabase


class CypherValidator:

    def __init__(self, uri, username, password):
        self.driver = GraphDatabase.driver(
            uri,
            auth=(username, password)
        )


    def validate(self, query):

        if not query:
            return False, "Empty query"


        if "MATCH" not in query.upper():
            return False, "Missing MATCH statement"


        forbidden = [
            "DELETE",
            "DROP",
            "REMOVE",
            "DETACH"
        ]


        for word in forbidden:

            if word in query.upper():
                return False, f"Unsafe keyword: {word}"


        try:

            with self.driver.session() as session:

                session.run(
                    "EXPLAIN " + query
                )

            return True, "Valid Cypher"


        except Exception as e:

            return False, str(e)