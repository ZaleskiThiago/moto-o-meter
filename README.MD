# 🏍️ Moto-o-Meter: Data Lake para Análise de Mercado (Versys-X 300)

O **Moto-o-Meter** é um pipeline de Engenharia de Dados ponta a ponta projetado para identificar as melhores oportunidades de compra da Kawasaki Versys-X 300 no mercado brasileiro. O projeto utiliza uma arquitetura moderna para transformar anúncios brutos em insights financeiros reais, comparando-os com a **Tabela Fipe**.

## 🏗️ Arquitetura do Projeto (Medallion Architecture)

O projeto segue os princípios de um Data Lakehouse, organizando os dados em três camadas de maturidade:

1.  **Bronze (Raw):** Dados brutos extraídos via Web Scraping (Webmotors e Mercado Livre) salvos em formato JSON.
2.  **Silver (Processed):** Processamento via **PySpark** para deduplicação (pelo link), limpeza de tipos e adição de colunas de auditoria (`data_processamento`).
3.  **Gold (Business Ready):** Enriquecimento dos dados através de um **Join** com a Tabela Fipe, classificação automática de versão (Standard vs Tourer) e cálculo de indicadores de oportunidade. Armazenado em **Apache Parquet**.

## 🛠️ Tecnologias Utilizadas

* **Linguagem:** Python 3.10 ou superior
* **Processamento Big Data:** PySpark (Apache Spark)
* **Armazenamento:** Apache Parquet (Formato colunar de alta performance)
* **Web Scraping:** Playwright / BeautifulSoup4
* **Lógica de Negócio:** Regex para classificação de modelos e Joins determinísticos.

## 📊 Indicadores de Oportunidade

O diferencial do projeto é o cálculo automatizado do **Gap de Mercado**:

-   **valor_diff:** Diferença nominal (R$) em relação à Tabela Fipe.
-   **percentual_diff_fipe:** Percentual de desconto ou ágio sobre a tabela oficial.
    -   *Exemplo:* Uma moto com **-12%** é classificada como uma excelente oportunidade de compra.

## 📦 Pré Requisitos

- Linux ou Windows rodando WSL 2 Para uso do Pyspark (Caminho mais fácil)
- Módulos do requirements (seja em venv ou diretamente, venv recomendado)

```bash
pip install -r requirements.txt
```

## 🚀 Como Executar

O script principal possui uma lógica de cache. Se a camada Gold já existir, ele exibe apenas os resultados; caso contrário, processa o Lake do zero.

```bash
python datalake_silver_gold.py
```

## 📋 Notas Adicionais
- Esse projeto é mais voltado a estudo e implementação do PySpark
- Os Scrapers podem funcionar para outros veículos/motos, mas seria necessário adequar o JSON da FIPE (esse preenchido dolorosamente na mão) e filtragem de versão diretamente em cada scraper
- O Scraper da Webmotors consegue lidar com o Captcha que pode ocorrer (Sorry Webmotors, é apenas para estudo)
- Os Scrapers não são o foco principal do projeto,os mesmos foram gerados em menos de 4 horas totais e disponibilizei para quem quiser adaptar ao seu modelo de moto desejada, o foco é o processamento de dados no PySpark seguindo o modelo de DataBricks
- Note que muita das vezes motos com percentual_diff_fipe alto tendem a ser pequena-monta ou recuperado de furto/passagem de leilão, o link foi disponibilizado para que possa validar no site
- Como a Versys x 300 é uma moto nichada, a base de dados tende a ser pequena, motos como a CB300F ou Honda CG150 podem funcionar melhor
- O Parquet gerado está sendo disponibilizado, você pode rodar novas consultas e gerar novos Parquets se for do desejo

## 📋 Créditos
- Pyspark - https://spark.apache.org/docs/latest/api/python/index.html
- BeautifulSoup 4 - https://beautiful-soup-4.readthedocs.io/en/latest/
- Playwright - https://playwright.dev/python/docs/api/class-playwright
- MercadoLivre - https://www.mercadolivre.com.br/
- WebMotors - https://www.webmotors.com.br/
