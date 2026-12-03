import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin
from typing import List

# Cabeçalhos padrão para simular um navegador real
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}


def fetch_website_contents(url: str, max_caracteres: int = 8000) -> str:
    """
    Extrai o título e o conteúdo limpo de uma página web.
    Mantém o rodapé preservado para capturar dados de contato e endereço.
    """
    response = requests.get(url, headers=HEADERS, timeout=15)
    response.raise_for_status()  # Lança erro se o site retornar 404, 500, etc.

    soup = BeautifulSoup(response.content, "html.parser")
    title = soup.title.string.strip() if soup.title and soup.title.string else "Sem título"

    if soup.body:
        # Remove apenas código técnico, mantendo o texto do corpo e do rodapé intactos
        for irrelevant in soup.body(["script", "style", "img", "input", "noscript", "svg"]):
            irrelevant.decompose()
        text = soup.body.get_text(separator="\n", strip=True)
    else:
        text = ""

    conteudo_completo = f"Título: {title}\n\n{text}"
    return conteudo_completo[:max_caracteres]


def fetch_website_links(url: str) -> List[str]:
    """
    Extrai todos os links da página e converte caminhos relativos (ex: /contato)
    em URLs completas (ex: https://site.com).
    """
    response = requests.get(url, headers=HEADERS, timeout=15)
    response.raise_for_status()

    soup = BeautifulSoup(response.content, "html.parser")
    links_completos = []

    for link in soup.find_all("a"):
        href = link.get("href")
        if href and not href.startswith(("#", "mailto:", "tel:", "javascript:")):
            # Transforma '/sobre' em 'https://site.com' automaticamente
            url_absoluta = urljoin(url, href.strip())
            links_completos.append(url_absoluta)

    return links_completos
