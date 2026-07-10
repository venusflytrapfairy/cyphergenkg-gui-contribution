# CypherGenKG GUI — Extended Contribution

This repository is a personal fork/extension of the original **CypherGenKG-GUI** project developed by the Zuse Institute Berlin (ZIB).

Original repository:
https://git.zib.de/lpusch/cyphergenkg-gui

Original paper:

Pusch, L. and Conrad, T. O. F. (2025).  
"Combining LLMs and Knowledge Graphs to Reduce Hallucinations in Biomedical Question Answering."  
BioMedInformatics, 5(4), 70.  
https://doi.org/10.3390/biomedinformatics5040070

## My Contribution

### Cypher Query Validation Layer

This repository adds a lightweight Cypher validation utility designed to improve the reliability of LLM-generated knowledge graph queries.

The added component:

- checks whether generated Cypher queries are empty or malformed
- verifies that queries contain required graph retrieval statements (`MATCH`)
- blocks potentially destructive Cypher operations (`DELETE`, `DROP`, `REMOVE`, `DETACH`)
- validates Cypher syntax before execution using Neo4j's `EXPLAIN` functionality

The goal of this extension is to introduce an additional safety layer between LLM-generated queries and knowledge graph execution, reducing failures caused by invalid or unsafe Cypher generation.

Added file:
cypher_validator.py

# pipeline extension
Natural Language Question
|
v
LLM
|
v
Generated Cypher Query
|
v
Cypher Validator <-- Added in this fork
|
v
Neo4j KG


---

# gui

This repository contains a web gui for querying knowledge graphs using llms and the instructions on how to use it.

## Getting started

### Installing python packages

Create a virtual environment using `python3 -m venv env-name`.

Activate the virtual environment using `source env-name/bin/activate`.

To install the python packages required to run this web gui, run
`pip install -r requirements.txt`

### Getting Neo4j

Download Neo4j from the [official website](https://neo4j.com/deployment-center/?desktop-gdb). You do not need admin rights for the Linux AppImage.

The AppImage can be started by navigating into the directory it is saved in and executing `./AppImageName`.

### Getting Ollama

Follow [this guide](https://github.com/ollama/ollama/blob/main/docs/linux.md) to install Ollama.

Use `ollama pull modelname` to pull the desired LLMs.

### Extracting subgraph from PrimeKG

Download the PrimeKG csv file from the [PrimeKG repository](https://github.com/mims-harvard/PrimeKG?tab=readme-ov-file).

Run `python convert_primekg.py --file_path path/to/kgfile.csv --out_dir desired/outdir/`.

This will create a 2-hop subgraph around "multiple sclerosis", make most of the bidirectional relationships unidirectional and rename some relationships accordingly.

### Importing graph into Neo4j

This can be done with a small sample KG using the `sample_kg.csv` or using the 2-hop PrimeKG subgraph.

To import the graph file into Neo4j, start the Neo4j AppImage, create a new project and add a new database. Make sure that the APOC plugin is installed.

Then, click on the three dots next to the DBMS and choose Open Folder > Import. Copy the 2-hop file into this directory.

Start the database.

Then, execute `python import_data.py --file_name kg_file-name.csv`.

Check that the data have been imported correctly into the database by checking in the Neo4j Browser.

### Using the GPT API
Export your Openai API key as an environment variable by running `export OPENAI_KEY="your-key"` in your terminal.

### Running Web Gui

Ensure that the Neo4j Database and Ollama are running. Then, run `streamlit run web_gui.py`.

When using the sample graph, check the graph file for an inspiration for questions.

The 50 benchmark questions can be found in `questions.tsv`.

## Citation

```bibtex
@Article{biomedinformatics5040070,
AUTHOR = {Pusch, Larissa and Conrad, Tim O. F.},
TITLE = {Combining LLMs and Knowledge Graphs to Reduce Hallucinations in Biomedical Question Answering},
JOURNAL = {BioMedInformatics},
VOLUME = {5},
YEAR = {2025},
NUMBER = {4},
ARTICLE-NUMBER = {70},
URL = {https://www.mdpi.com/2673-7426/5/4/70},
ISSN = {2673-7426},
DOI = {10.3390/biomedinformatics5040070}
}
```

## License

MIT License

Copyright (c) 2024 Zuse-Institut Berlin

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
