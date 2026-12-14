"""起動前の準備: 同梱の参照データをDBに入れ、ログイン用ユーザーと表の説明（検索用）を用意する。
何度実行しても同じ状態になるように作ってある。"""
import os
import pandas as pd
import psycopg
from sqlalchemy import create_engine

from variables import COMMPASS_DB_URI, COMMPASS_DSN, EMBEDDINGS_MODEL_PROVIDER, EMBEDDINGS_TABLE_SUFFIX
from security import get_password_hash

REF = "/refdata"
engine = create_engine(COMMPASS_DB_URI)


def load_tables():
    os_df = pd.read_csv(f"{REF}/os.csv")
    pfs_df = pd.read_csv(f"{REF}/pfs.csv")
    surv = os_df.merge(pfs_df, on="public_id", how="outer")
    surv.to_sql("stand_alone_survival", engine, if_exists="replace", index=False)

    cov = pd.read_csv(f"{REF}/cox_ph_covariates_os.csv")
    patient = pd.DataFrame({
        "public_id": cov["PUBLIC_ID"],
        "d_pt_age": cov["D_PT_age"],
        "d_pt_gender": cov["D_PT_gender_Male"].map({1: 1, 0: 2}),
        "d_pt_iss": 1 + cov["D_PT_iss_II"] + 2 * cov["D_PT_iss_III"],
    })
    patient.to_sql("per_patient", engine, if_exists="replace", index=False)

    annot = pd.read_csv(f"{REF}/gene_annotation.tsv", sep="\t", dtype={"chromosome": "str"})
    annot.to_sql("gene_annotation", engine, if_exists="replace", index=False, chunksize=5000)

    mad = pd.read_csv(f"{REF}/gene_log2tpm_mad.csv")
    mad.to_sql("gene_expression_summary", engine, if_exists="replace", index=False, chunksize=5000)
    print(f"[seed] tables loaded: survival={len(surv)} patients={len(patient)} genes={len(annot)}")


def ensure_user():
    username = os.environ.get("LOCAL_USERNAME", "me")
    password = os.environ["LOCAL_PASSWORD"]
    with psycopg.connect(COMMPASS_DSN) as conn, conn.cursor() as cur:
        cur.execute(
            """INSERT INTO auth.users (username, email, hashed_password, is_verified)
               VALUES (%s, NULL, %s, TRUE)
               ON CONFLICT (username) DO UPDATE SET hashed_password = EXCLUDED.hashed_password, is_verified = TRUE""",
            (username, get_password_hash(password)),
        )
    print(f"[seed] login user ready: {username}")


TABLE_DOCS = [
    "Table `stand_alone_survival`: right-censored survival data per patient. Columns: public_id (e.g. MMRF_1014), "
    "oscdy (overall survival time in days), censos (1=death occurred, 0=censored), pfscdy (progression-free survival time in days), "
    "censpfs (1=progression or death occurred, 0=censored).",
    "Table `per_patient`: baseline clinical characteristics per patient. Columns: public_id, d_pt_age (age at diagnosis in years), "
    "d_pt_gender (1=Male, 2=Female), d_pt_iss (International Staging System stage 1, 2 or 3).",
    "Table `gene_annotation`: GRCh38 gene annotation. Columns: gene_stable_id (Ensembl ID e.g. ENSG00000109685), chromosome, "
    "start_pos, end_pos, strand, gene_description, gene_symbol (e.g. NSD2), gene_type (e.g. protein_coding, lncRNA).",
    "Table `gene_expression_summary`: cohort-wide gene expression summary. Columns: gene (Ensembl ID), median_log2 "
    "(median of log2(tpm+1) expression), mad_log2 (median absolute deviation of log2(tpm+1)). No per-patient expression is available.",
]


def ensure_embeddings():
    key = os.environ.get("OPENAI_API_KEY", "")
    if not key.startswith("sk-"):
        print("[seed] OPENAI_API_KEY is not set yet: skipped table descriptions")
        return
    from vectorstore import pg_engine, connect_store
    table = EMBEDDINGS_MODEL_PROVIDER + EMBEDDINGS_TABLE_SUFFIX
    with psycopg.connect(COMMPASS_DSN) as conn, conn.cursor() as cur:
        cur.execute("SELECT to_regclass(%s)", (f"document_embeddings.{table}",))
        exists = cur.fetchone()[0] is not None
        count = 0
        if exists:
            cur.execute(f'SELECT count(*) FROM document_embeddings."{table}"')
            count = cur.fetchone()[0]
    if not exists:
        pg_engine.init_vectorstore_table(table_name=table, vector_size=3072, schema_name="document_embeddings")
    if count == 0:
        connect_store().add_texts(TABLE_DOCS)
        print(f"[seed] table descriptions embedded: {len(TABLE_DOCS)}")


if __name__ == "__main__":
    load_tables()
    ensure_user()
    ensure_embeddings()
