import asyncio
from playwright.async_api import async_playwright
from bs4 import BeautifulSoup
from datetime import datetime
import re # Regex para caso de Next.js e CSS Modules do Webmotors
import json

async def run_scraper_webmotors(url: str,cli_debug=True):
    async with async_playwright() as p:

        browser = await p.chromium.launch(headless=False, slow_mo=1500)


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

        try:
            # Tenta localizar o botão de captcha
            botao = await page.wait_for_selector('#px-captcha', timeout=10000)
            if botao:
                box = await botao.bounding_box()
                # Move o mouse para o centro do botão
                await page.mouse.move(box['x'] + box['width'] / 2, box['y'] + box['height'] / 2)
                # Pressiona e segura por uns 5 a 10 segundos (tempo comum do PX)
                await page.mouse.down()
                await asyncio.sleep(12) 
                await page.mouse.up()
            else:
                print("Sem captcha agora")
        except:
            print("Sem captcha agora")

        # Rolagem para carregar o lazy loading
        await page.mouse.wheel(0, 1500)
        await page.wait_for_timeout(2000)

        content = await page.content()
        soup = BeautifulSoup(content, 'html.parser')
        items = soup.find_all('div', class_=re.compile(r'^_Card_'))
        print(f"Encontrados {len(items)} itens.")
        #Pega o ano atual
        ano_atual = datetime.now().strftime("%Y")

        data = []
        for item in items:
            """
            #=============================================
            #====== SCRAPE WEBMOTORS ==================
            #=============================================
            """
            anuncio = item.find('div', class_=re.compile(r'^_BodyContent_'))
            if anuncio == None:
                print("anuncio vazio, pulando")
                continue
            # print(anuncio)
            
            link_element = anuncio.find('a', class_=re.compile(r'^_Link_'))
            if link_element == None:
                print("anuncio vazio, pulando")
                continue
            title_element = link_element.find('h2')
            title = title_element.text
            link = link_element['href']
            print(f"Title: {title_element.text}")
            print(f"Link: {link_element['href']}")

            atributes = anuncio.find('div', class_=re.compile(r'^_Cell_'))
            if atributes:
                list_atributes = atributes.find_all('div', class_=re.compile(r'^_CellItem_'))
                ano = list_atributes[0].find('p').text 
                km = list_atributes[1].find('p').text 
                print(f"ANO: {ano} km: {km}")
            else:
                print("Não achei atributo de km e ano")

            # _BodyItem_nkhfo_50 com data_position=bottom para info de preço com p class contendo info 
            price_element = anuncio.find('div', 
                          class_=re.compile(r'^_BodyItem_'), 
                          attrs={"data-position": "bottom"})
            
            price_p_tag = price_element.find('p')
            price = price_p_tag.text
            print(price)

            """
            #=============================================
            #====== INFO CLEANSING ==================
            #=============================================
            Ano vem em formato ano_fabricacao/ano_modelo vamos usar o segundo
            KM vem com o pós fixo padrão
            Preço vem com o R$ para limpeza
            """
            float_price = price.upper().replace("R$","").replace(".","").strip()
            print(float_price)
            int_ano = int(ano.split("/")[1].strip())
            print(int_ano)
            float_km = float(km.upper().replace("KM","").strip())
            print(float_km)

            #Calculo idade da moto
            idade_moto = (int(ano_atual) - int_ano)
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
    url_webmotors = "https://www.webmotors.com.br/motos/sp/kawasaki/versys-x-300?autocomplete=versys&autocompleteTerm=KAWASAKI%20VERSYS-X%20300&lkid=1705&tipoveiculo=motos&estadocidade=S%C3%A3o%20Paulo&marca1=KAWASAKI&modelo1=VERSYS-X%20300&page=1"
    lista_anuncios = []
    # Executa e salva os dados
    try:
        extraido_tudo = False
        index_holder = 1
        while not extraido_tudo:
            #Vamos ter que implementar a paginação
            anuncios = asyncio.run(run_scraper_webmotors(url_webmotors))
            lista_anuncios.extend(anuncios)
            print(f"Sucesso! {len(anuncios)} anúncios salvos em memoria'")
            if len(anuncios) >= 45:
                #Ainda precisa ir para a próxima página
                index_holder +=1
                url_webmotors = f"https://www.webmotors.com.br/motos/sp/kawasaki/versys-x-300?autocomplete=versys&autocompleteTerm=KAWASAKI%20VERSYS-X%20300&lkid=1705&tipoveiculo=motos&estadocidade=S%C3%A3o%20Paulo&marca1=KAWASAKI&modelo1=VERSYS-X%20300&page={index_holder}"
                continue
            else:
                extraido_tudo = True
                break
        
        print(f"Finalizado a extração total de {len(lista_anuncios)} anuncios")
        with open(f'json/bronze_motos_webmotors_{datetime.now().strftime("%Y%m%d")}.json', 'w', encoding='utf-8') as f:
                json.dump(lista_anuncios, f, ensure_ascii=False, indent=4)
    
    except Exception as e:
        print(f"Erro ao rodar o scraper: {e}")