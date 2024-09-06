import argparse
import pandas as pd

parser = argparse.ArgumentParser()
parser.add_argument("--file_path", type=str)
parser.add_argument("--out_dir", type=str)
args = parser.parse_args()

kg = pd.read_csv(args.file_path)
one_graph = kg[(kg.x_name == "multiple sclerosis") | (kg.y_name == "multiple_sclerosis")]
one_hop = list(set(list(one_graph.x_name) + list(one_graph.y_name)))
df = kg[(kg.x_name.isin(one_hop)) | (kg.y_name.isin(one_hop))]

df['relation'] = df['relation'].str.replace('drug_protein','protein_drug')
df['relation'] = df['relation'].str.replace('off-label use','off_label_use')
df['relation'] = df['relation'].str.replace('phenotype_protein','protein_phenotype')
df['relation'] = df['relation'].str.replace('disease_protein','protein_disease')
df['relation'] = df['relation'].str.replace('molfunc_protein','protein_molfunc')
df['relation'] = df['relation'].str.replace('cellcomp_protein','protein_cellcomp')
df['relation'] = df['relation'].str.replace('bioprocess_protein','protein_bioprocess')
df['relation'] = df['relation'].str.replace('exposure_disease','disease_exposure')
df['relation'] = df['relation'].str.replace('pathway_protein','protein_pathway')

df_final = df[~((df['relation'] == 'protein_drug') & (df['x_type'] == 'drug'))]
df_final = df_final[~((df_final['relation'] == 'protein_phenotype') & (df_final['x_type'] == 'effect/phenotype'))]
df_final = df_final[~((df_final['relation'] == 'protein_disease') & (df_final['x_type'] == 'disease'))]
df_final = df_final[~((df_final['relation'] == 'drug_effect') & (df_final['x_type'] == 'effect/phenotype'))]
df_final = df_final[~((df_final['relation'] == 'contraindication') & (df_final['x_type'] == "disease"))]
df_final = df_final[~((df_final['relation'] == 'indication') & (df_final['x_type'] == "disease"))]
df_final = df_final[~((df_final['relation'] == 'off_label_use') & (df_final['x_type'] == "disease"))]
df_final = df_final[~((df_final['relation'] == 'disease_phenotype_negative') & (df_final['x_type'] == 'effect/phenotype'))]
df_final = df_final[~((df_final['relation'] == 'disease_phenotype_positive') & (df_final['x_type'] == 'effect/phenotype'))]
df_final = df_final[~((df_final['relation'] == 'protein_molfunc') & (df_final['x_type'] == "molecular_function"))]
df_final = df_final[~((df_final['relation'] == 'protein_cellcomp') & (df_final['x_type'] == "cellular_component"))]
df_final = df_final[~((df_final['relation'] == 'protein_bioprocess') & (df_final['x_type'] == "biological_process"))]
df_final = df_final[~((df_final['relation'] == 'exposure_protein') & (df_final['x_type'] == "gene/protein"))]
df_final = df_final[~((df_final['relation'] == 'disease_exposure') & (df_final['x_type'] == "exposure"))]
df_final = df_final[~((df_final['relation'] == 'exposure_bioprocess') & (df_final['x_type'] == "biological_process"))]
df_final = df_final[~((df_final['relation'] == 'exposure_molfunc') & (df_final['x_type'] == "molecular_function"))]
df_final = df_final[~((df_final['relation'] == 'exposure_cellcomp') & (df_final['x_type'] == "cellular_component"))]
df_final = df_final[~((df_final['relation'] == 'protein_pathway') & (df_final['x_type'] == "pathway"))]
df_final = df_final[~((df_final['relation'] == 'anatomy_protein_present') & (df_final['x_type'] == "gene/protein"))]
df_final = df_final[~((df_final['relation'] == 'anatomy_protein_absent') & (df_final['x_type'] == "gene/protein"))]
df_final['x_type'] = df_final['x_type'].str.replace('gene/protein','gene_protein')
df_final['y_type'] = df_final['y_type'].str.replace('gene/protein','gene_protein')
df_final['x_type'] = df_final['x_type'].str.replace('effect/phenotype','effect_phenotype')
df_final['y_type'] = df_final['y_type'].str.replace('effect/phenotype','effect_phenotype')

df_final.to_csv(args.out_path + "two_hop_kg.csv")