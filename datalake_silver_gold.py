from pyspark.sql import SparkSession
from pyspark.sql.functions import col, lit, current_timestamp, round
import os

def process_moto_lake():

    """ 
    #=============================================
    #====== CREATING SPARK OBJECT ==============
    #=============================================
    """
    spark = SparkSession.builder \
        .appName("MotoOMeter_Lake") \
        .getOrCreate()
    
    """ 
    #=============================================
    #==== LOAD DATA INTO DATALAKE/BRONZE LEVEL ===
    #=============================================
    A coleta foi pensada em um Datalake quando gerei os Scrapers, então o trabalho de sanitização é baixo, 
    """
    df_bronze = spark.read.option("multiline", "true").json("json/bronze_motos_*.json")
    df_fipe = spark.read.option("multiline", "true").json("json/fipe_vx300.json")

    """ 
    #=============================================
    #====== REMOÇÃO DUPLICATAS | SILVER LEVEL  ===
    #=============================================
    ADICIONANDO COLUNA DE DATA_PROCESSAMENTO/timestamp
    """
    df_silver = df_bronze.dropDuplicates(["link"]) \
        .withColumn("data_processamento", current_timestamp())
    
    
    """ 
    #=============================================
    #====== ADICIONANDO COLUNAS DE FIPE  =========
    #=============================================
    CRUZA ANO E VERSÃO PARA TRAZER OS DADOS DA FIPE (DF_GOLD <- DF_FIPE)
    """
    df_gold = df_silver.join(df_fipe, ["ano", "versao"], "left")

    """ 
    #=============================================
    #====== SELECT SÓ O ESSENCIAL ================
    #=============================================
    """
    df_gold_final = df_gold.select(
    "titulo",
    "ano",
    "versao",
    "km",
    "preco",
    "preco_fipe",
    "link"
)
    """ 
    #=============================================
    #====== CRIAÇÃO METRICAS COMPARATIVAS  =======
    #=============================================
    CRIAMOS AS COLUNAS DE PORCENTAGEM DA DIFERENÇA DE PREÇO
    ASSIM COMO O VALOR DA DIFERENÇA PARA RÁPIDA COMPARAÇÃO
    """   
    df_final = df_gold_final.withColumn(
        "percentual_diff_fipe", 
        round(((col("preco") - col("preco_fipe")) / col("preco_fipe")) * 100, 2)
    ).withColumn(
        "valor_diff", 
        round(col("preco") - col("preco_fipe"), 2)
    )

    """ 
    #=============================================
    #====== ANALISE DE RESULTADOS DESEJAVEIS  ====
    #=============================================
    FILTRAMOS OS RESULTADOS ONDE O PERCENTUAL DE DIFERENÇA É BOM (NO CASO NEGATIVO PARA PREÇO BAIXO)
    SELECIONAMOS APENAS O DESEJÁVEL DE INFORMAÇÕES E LINK PARA ACESSO (IDEAL DASHBOARD/EXTRAÇÃO)
    """
    # qtde_results = 20
    # print(f"TOP {qtde_results} OPORTUNIDADES ENCONTRADAS:")
    # df_final.filter(col("percentual_diff_fipe") < 0) \
    #         .select("titulo", "ano", "versao", "preco", "preco_fipe", "percentual_diff_fipe", "valor_diff" , "link") \
    #         .orderBy("percentual_diff_fipe") \
    #         .show(qtde_results, truncate=30)

    """ 
    #=============================================
    #====== SALVANDO EM PARQUET   ================
    #=============================================
    """
    df_final.write.mode("overwrite").parquet("datalake/gold/versys_analise")
    
    print("Data Lake atualizado com sucesso em datalake/gold/versys_analise")

if __name__ == "__main__":
    spark = SparkSession.builder.appName("MotoOMeter_Manager").getOrCreate()
    
    percentual_filtragem = -10 # No caso queremos todas as motos que são 10% mais baratas em relação a FIPE
    """ 
    #=============================================
    #====== SE JÁ EXISTIR O PARQUET   ============
    #=============================================
    """
    if os.path.exists("datalake/gold/versys_analise"):
        print("Carregando arquivo parquet para consulta")
        
    else:
        print("Indo gerar o Parquet primeiro para realizar a consulta posteriormente")
        process_moto_lake()

    df_final = spark.read.parquet("datalake/gold/versys_analise")
    
    df_final.select("titulo", "ano", "versao", "preco", "preco_fipe", "percentual_diff_fipe", "valor_diff" , "link") \
    .filter(col("percentual_diff_fipe") < percentual_filtragem) \
    .orderBy("percentual_diff_fipe") \
    .show(truncate=False)