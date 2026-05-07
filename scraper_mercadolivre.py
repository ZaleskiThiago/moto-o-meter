import asyncio
from playwright.async_api import async_playwright
from bs4 import BeautifulSoup
from datetime import datetime
import json

async def run_scraper_mercadolivre(url: str,cli_debug=False):
    async with async_playwright() as p:

        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36",
            viewport={'width': 1920, 'height': 1080}
        )
        
        page = await context.new_page()

        """
        #=============================================
        #====== STEALTH INJECT ==================
        #=============================================
        """
        await page.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined
            });
        """)
        # ---------------------------

        print(f"Acessando: {url}")
        await page.goto(url, wait_until="domcontentloaded")
        
        # Rolagem para carregar o lazy loading
        await page.mouse.wheel(0, 1500)
        await page.wait_for_timeout(2000)

        content = await page.content()
        soup = BeautifulSoup(content, 'html.parser')
        
        items = soup.find_all('div', class_='ui-search-result__wrapper')
        print(f"Encontrados {len(items)} itens.")

        ano_atual = datetime.now().strftime("%Y")

        data = []
        for item in items:
            """
            #=============================================
            #====== SCRAPE MERCADOLIVRE ==================
            #=============================================
            """
            anuncio = item.find('a', class_='poly-component__title')
            title = anuncio.text.strip()
            
            price = item.find('span', class_='andes-money-amount__fraction')
            #Ajuste formatação para que o preço vá corretamente (locale things)
            float_price = float(price.text.replace(".","").strip())
            
            link = anuncio['href']

            atributes = item.find('ul', class_='poly-attributes_list')
            if atributes:
                #1° <li> é Ano
                #2° <li> é KM
                li_list = atributes.find_all('li')
                ano = li_list[0].text.strip()
                km = li_list[1].text.upper().replace("KM",'').strip()
                float_km = float(km)
            
            """
            #=============================================
            #====== Calculo Idade Veículo ==================
            #=============================================
            """
            int_ano = int(ano)
            int_ano_atual = int(ano_atual)
            idade_moto = (int_ano_atual - int_ano)

            if "TOURER" in title.upper() or "TR" in title.upper():
                versao = "TR"
            else:
                versao = "STD"

            if title and float_price:
                produto = {
                    "titulo": title,
                    "ano" : int_ano,
                    "versao" : versao,
                    "idade" : idade_moto,
                    "km" : float_km,
                    "preco": float_price,
                    "link": link
                }
                data.append(produto)
                if cli_debug:
                    print(f"{produto['titulo']} - Ano: {produto['ano']} KM: {produto['km']} R$ {produto['preco']} - Link: {produto['link']}")

        await browser.close()
        return data

if __name__ == "__main__":
    url_ml = "https://lista.mercadolivre.com.br/versys-x-300"
    lista_anuncios = []
    # Executa e salva os dados
    try:
        extraido_tudo = False
        index_holder = 0
        while not extraido_tudo:
            #Vamos ter que implementar a paginação
            anuncios = asyncio.run(run_scraper_mercadolivre(url_ml))
            lista_anuncios.extend(anuncios)
            print(f"Sucesso! {len(anuncios)} anúncios salvos em memoria'")
            if len(anuncios) >= 48:
                #Ainda precisa ir para a próxima página
                index_holder += (len(anuncios))+1
                url_ml = f"https://lista.mercadolivre.com.br/veiculos/motos/versys-x-300_Desde_{index_holder}_NoIndex_True"
                continue
            else:
                extraido_tudo = True
                break
        
        print(f"Finalizado a extração total de {len(lista_anuncios)} anuncios")
        
        #Escreve nosso Json
        with open(f'json/bronze_motos_mercadolivre_{datetime.now().strftime("%Y%m%d")}.json', 'w', encoding='utf-8') as f:
                json.dump(lista_anuncios, f, ensure_ascii=False, indent=4)
    
    except Exception as e:
        print(f"Erro ao rodar o scraper: {e}")