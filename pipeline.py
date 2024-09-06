import argparse
from langchain_community.graphs import Neo4jGraph
import re
#from langchain_openai import ChatOpenAI
from langchain_community.llms import Ollama
from langchain.prompts import PromptTemplate
import pandas as pd


def create_name_type_dict(df):
    name_type_dict = {}
    for row in df.itertuples(index=False):
        if row.x_name not in name_type_dict:
            name_type_dict[row.x_name] = row.x_type
        if row.y_name not in name_type_dict:
            name_type_dict[row.y_name] = row.y_type
    return name_type_dict


def get_rel_dir_dict(schema):
    rel_dir_dict = {}
    full_relations = schema.split("The relationships:")[-1].strip().split("\n")
    for fr in full_relations:
        parts = re.split(r"[()]", fr)[1:-1]
        relation = parts[1][3:-3]
        rel_dir_dict[relation] = {"left": parts[0][1:], "right": parts[2][1:]}
    return rel_dir_dict


def get_node_types(schema):
    node_types = [
        x.split(" ")[0]
        for x in schema.split("Node properties:\n")[1]
        .split("\nRelationship properties:")[0]
        .split("\n")
    ]
    return node_types


def get_dir_dict(rel_dir_dict):
    dir_dict = {}
    for relation, sides in rel_dir_dict.items():
        left, right = sides["left"], sides["right"]
        if left not in dir_dict:
            dir_dict[left] = {}
        if right not in dir_dict[left]:
            dir_dict[left][right] = relation
        else:
            # If this case is possible, you might want to append to a list or handle duplicates differently
            dir_dict[left][right] = (
                [dir_dict[left][right], relation]
                if not isinstance(dir_dict[left][right], list)
                else dir_dict[left][right] + [relation]
            )
    return dir_dict


def syntax_node_checker(cypher):
    pattern = re.compile(r"RETURN(.*?)(?=LIMIT|ORDER BY|COUNT|$)", re.IGNORECASE)
    match = pattern.search(cypher)
    ret = match.group(1).strip()
    new_ret = ret
    for r in ret.split(","):
        if not r:
            # if it ends with a comma, the last one is empty
            continue
        r = r.strip()
        r = r.replace(";", "")
        if ".name" in r:
            r = r.replace(".name", "")
        else:
            new_ret = new_ret.replace(r, f"{r}.name")
        # check if the name is assigned to a node
        if r + ":" in cypher:
            # all is how it should be
            pass
        else:
            # if it is not
            # check if there is a node with that name
            if ":" + r in cypher:
                # name the node same as the node type
                cypher = cypher.replace(f":{r}", f"{r}:{r}")
            else:
                # nothing has that name and there is no node with that name
                # --> nothing can be done to fix this
                continue
    cypher = cypher.replace(f"RETURN {ret}", f"RETURN {new_ret}")
    return cypher


def get_new_rel(relation, partner, partner_side, node_type, dir_dict):
    type_pattern = r"(?<=:)\s*(\w+)"
    if relation[-1] == ">":
        if partner_side == "left":
            direction = "to_me"
        elif partner_side == "right":
            direction = "from_me"
    elif relation[0] == "<":
        if partner_side == "left":
            direction = "from_me"
        elif partner_side == "right":
            direction = "to_me"
    partner_type = re.search(type_pattern, partner).group(1)
    if direction == "to_me":
        # look for relation that goes from partner to this
        if node_type in dir_dict[partner_type]:
            new_rel = dir_dict[partner_type][node_type]
            if partner_side == "left":
                return f"-[:{new_rel}]->"
            elif partner_side == "right":
                return f"<-[:{new_rel}]-"
        # look for relation that goes from this to partner
        elif partner_type in dir_dict[node_type]:
            # this is switched from original!
            new_rel = dir_dict[node_type][partner_type]
            if partner_side == "left":
                return f"<-[:{new_rel}]-"
            elif partner_side == "right":
                return f"-[:{new_rel}]->"
        else:
            return None
    elif direction == "from_me":
        # look for relation that goes from this to partner
        if partner_type in dir_dict[node_type]:
            new_rel = dir_dict[node_type][partner_type]
            if partner_side == "left":
                return f"<-[:{new_rel}]-"
            elif partner_side == "right":
                return f"-[:{new_rel}]->"
        # look for relation that goes from partner to this
        elif node_type in dir_dict[partner_type]:
            # this is switched from original!
            new_rel = dir_dict[partner_type][node_type]
            if partner_side == "left":
                return f"-[:{new_rel}]->"
            elif partner_side == "right":
                return f"<-[:{new_rel}]-"
        else:
            return None


def node_checker(cypher, dir_dict, name_type_dict):
    pattern = r""":(\w+)\s*\{name:\s*["']([^"]+)["']"""
    parts = re.split(r"[()]", cypher)
    parts = parts[1:-1]  # remove match and return
    for i, p in enumerate(parts):
        if "{name:" in p:
            original_block = ""
            new_block = ""
            search = re.search(pattern, p)
            node_type = search.group(1)
            node_name = search.group(2)
            if node_name in name_type_dict:
                new_type = name_type_dict[node_name]
                if node_type != new_type:
                    # if it is not the leftmost element
                    if i > 0:
                        relation = parts[i - 1]
                        partner = parts[i - 2]
                        # otherwise, the thing to the left is not a relation
                        if "[" in relation:
                            new_left_rel = get_new_rel(
                                relation=relation,
                                partner=partner,
                                partner_side="left",
                                node_type=new_type,
                                dir_dict=dir_dict,
                            )
                            if not new_left_rel:
                                continue
                            original_block += relation
                            new_block += new_left_rel
                    original_block += f"({p})"
                    new_block += f"({p.replace(node_type, new_type)})"
                    # if it is not the rightmost element
                    if i != (len(parts) - 1):
                        relation = parts[i + 1]
                        partner = parts[i + 2]
                        # otherwise, the thing to the right is not a relation
                        if "[" in relation:
                            new_right_rel = get_new_rel(
                                relation=relation,
                                partner=partner,
                                partner_side="right",
                                node_type=new_type,
                                dir_dict=dir_dict,
                            )
                            if not new_right_rel:
                                continue
                            original_block += relation
                            new_block += new_right_rel
            # node name doesnt exist
            else:
                pass
            cypher = cypher.replace(original_block, new_block)
    return cypher


def relation_checker(cypher, node_types, rel_dir_dict):
    node_pattern = r":?([^:\s]+)(?:[\s\{\)]|$)"
    relation_pattern = r"\[:?(?:[^:\]]+:)?([^}\[\]{]+)\]"
    parts = re.split(r"[()]", cypher)
    parts = parts[1:-1]  # remove match and return
    for i, p in enumerate(parts):
        # look for relationships
        if "-[" in p:
            try:
                left = re.search(node_pattern, parts[i - 1]).group(1)
                right = re.search(node_pattern, parts[i + 1]).group(1)
                print(left)
                print(right)
                if left not in node_types or right not in node_types:
                    continue
            except:
                continue
            relation = re.search(relation_pattern, p).group(1)
            print(relation)
            print(rel_dir_dict)
            # from right to left
            if p[0] == "<":
                if not (
                    rel_dir_dict[relation]["left"] == right
                    and rel_dir_dict[relation]["right"] == left
                ):
                    correct_r = p[1:] + ">"
                    cypher = cypher.replace(p, correct_r)
            # from left to right
            elif p[-1] == ">":
                if not (
                    rel_dir_dict[relation]["left"] == left
                    and rel_dir_dict[relation]["right"] == right
                ):
                    print(f"wrong direction {p}")
                    correct_r = "<" + p[:-1]
                    cypher = cypher.replace(p, correct_r)
    return cypher


def query_cypher(query, graph):
    answer = graph.query(query)
    return answer


def check_cypher(cypher, dir_dict, rel_dir_dict, name_type_dict, node_types):
    cypher = syntax_node_checker(cypher=cypher)
    cypher = node_checker(
        cypher=cypher, dir_dict=dir_dict, name_type_dict=name_type_dict
    )
    cypher = relation_checker(
        cypher=cypher, node_types=node_types, rel_dir_dict=rel_dir_dict
    )
    return cypher


def parse_cypher_aimessage(aimessage):
    if isinstance(aimessage, str):
        content = aimessage
    else:
        content = aimessage.content
    if content.startswith("```cypher") and content.endswith("```"):
        # Remove the initial and final characters that define the Markdown code block
        content = content[10:-3].strip()
        result = content
    else:
        content = content.split("\n")
        result = []
        found = False
        for c in content:
            if "MATCH" in c:
                result.append(c)
                found = True
                if "RETURN" in c:
                    break
                continue
            if found:
                result.append(c)
                if "RETURN" in c:
                    break
        result = "\n".join(result)
    return result


def parse_neo4j_results(output_list):
    def extract_from_dict(d):
        all_values = []
        for value in d.values():
            if isinstance(value, dict):
                extract_from_dict(value)
            else:
                all_values.append(value)
        return all_values

    results = []
    for d in output_list:
        for value in d.values():
            if isinstance(value, dict):
                new_vals = extract_from_dict(value)
                results.extend(new_vals)
            else:
                results.append(value)
    results = list(set(results))
    return results


def get_result_df(result_dict):
    df = pd.DataFrame.from_dict(result_dict, orient="index")

    # Reset index to make the outer keys a separate column
    df.reset_index(inplace=True)
    df.rename(columns={"index": "question"}, inplace=True)
    return df


def get_alternative_dict(path):
    alternative_df = pd.read_csv(path, sep="\t")
    alternative_dict = {}
    for q, a in zip(alternative_df.question, alternative_df.answer):
        a_list = []
        if pd.isna(a):
            a = [None]
        else:
            a = a.split("|")
        for sub in a:
            if pd.isna(sub):
                a_list.append(None)
            else:
                a_list.append(sub.split(";"))
        alternative_dict[q] = a_list
    return alternative_dict


def get_correct_dict(result_dict, question_answer_dict, alternative_dict):
    correct_dict = {}

    for q, a_dict in result_dict.items():
        a = a_dict["result"]
        try:
            if set(a) == set(question_answer_dict[q]):
                correct_dict[q] = True
            else:
                correct_dict[q] = False
                if q in alternative_dict:
                    possible_answers = alternative_dict[q]
                    if not a:
                        if None in possible_answers:
                            print(f"possible alternative for question {q}")
                    else:
                        for pa in possible_answers:
                            if set(a) == set(pa):
                                correct_dict[q] = True
                                break
        except Exception as e:
            print(e)
            correct_dict[q] = False
    return correct_dict