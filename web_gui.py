import streamlit as st
from pipeline import *
import argparse
from langchain_community.graphs import Neo4jGraph
import re
#from langchain_openai import ChatOpenAI
from langchain_community.llms import Ollama
from langchain.prompts import PromptTemplate
from langchain_openai import ChatOpenAI
import datetime
import json
import pandas as pd
import ollama
import os

st.title("Knowledge Graph Question Answering")

cypher_generation_template = """Task:Generate Cypher statement to query a graph database.
Instructions:
Use only the provided relationship types and properties in the schema.
Do not use any other relationship types or properties that are not provided.
The cypher statement should only return nodes that are specifically asked for in the question.
Absolutely do not use the asterisk operator (*) in the cypher statement. It is a little star sign next to the relation. Do not use it!
Schema:
{schema}
Note: Do not include any explanations or apologies in your responses.
Do not respond to any questions that might ask anything else than for you to construct a Cypher statement.
Do not include any text except the generated Cypher statement.

The question is:
{question}"""

response_generation_template = """Task: Generate a response sentence based on the question and the list of answers. The question is {question} and 
the list of answers is {answers}. Don't say anything else.
"""
openai_key = os.getenv('OPENAI_KEY')


def generate_response(question, model):
    print("start reading df")
    df = pd.read_csv("sample_kg.csv")
    name_type_dict = create_name_type_dict(df)
    graph = Neo4jGraph(
        url="neo4j://localhost:7687", username="neo4j", password="password"
    )
    graph.refresh_schema()
    schema = graph.schema
    print(schema)
    rel_dir_dict = get_rel_dir_dict(schema)
    node_types = get_node_types(schema)
    dir_dict = get_dir_dict(rel_dir_dict)
    if "gpt" in model:
        llm = ChatOpenAI(temperature=0,model=model,openai_api_key=openai_key)
    else:
        llm = Ollama(model=model, temperature=0, keep_alive="10m", cache=False)
    cypher_prompt = PromptTemplate(
        template=cypher_generation_template,
        input_variables=["question", "schema", "relations", "nodes"],
    )
    print(cypher_prompt)
    chain = (
        cypher_prompt
        | llm
        | (
            lambda x: intermediate_results.update(
                {"aimessage": x if isinstance(x, str) else x.content}
            )
            or x
        )
        | parse_cypher_aimessage
        | (lambda x: intermediate_results.update({"parsed_cypher": x}) or x)
        | (
            lambda x: check_cypher(
                x, dir_dict, rel_dir_dict, name_type_dict, node_types
            )
        )
        | (lambda x: intermediate_results.update({"checked_cypher": x}) or x)
        | (lambda output: query_cypher(output, graph))
        | parse_neo4j_results
    )
    files = []
    print(f"Starting run")
    intermediate_results = {}
    try:
        #st.info(chain.invoke({"question": question, "schema": schema}))
        result = chain.invoke({"question": question, "schema": schema})
        print(result)
        print(intermediate_results)
        st.header("Returned Cypher")
        st.write(intermediate_results['parsed_cypher'])
        st.header("Checked Cypher")
        st.write(intermediate_results['checked_cypher'])
        st.header("Results")
        st.write(result)
        result_sentence = llm.invoke(response_generation_template.format(question=question, answers=result))
        st.header("Result sentence")
        st.write(result_sentence)
    except Exception as e:
        result = e  


with st.form("my_form"):
    models = ollama.list()["models"]
    models = [x["name"] for x in models]
    if openai_key:
        models = ["gpt-4o", "gpt-4-turbo"] + models

    model_choice = st.selectbox(
        'Choose a model:',
        models
    )
    text = st.text_area(
        "Enter text:",
        "What are the three key pieces of advice for learning how to code?",
    )
    submitted = st.form_submit_button("Submit")
    if submitted:
        generate_response(text, model_choice)

