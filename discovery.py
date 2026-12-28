"""Fuentes adicionales y selección local, sin llamadas al modelo."""
import datetime as dt
import json
import re
from urllib.parse import urlsplit, urlunsplit, parse_qsl, urlencode

EXTRA = {
    "Product Hunt":"https://www.producthunt.com/feed",
    "Google Cloud":"https://cloudblog.withgoogle.com/rss/",
    "Cloudflare":"https://blog.cloudflare.com/rss/",
    "Vercel":"https://vercel.com/atom",
    "Cursor":"https://cursor.com/atom.xml",
    "Windsurf":"https://windsurf.com/blog/rss.xml",
    "Ollama":"https://github.com/ollama/ollama/releases.atom",
    "Lobsters":"https://lobste.rs/rss",
    "Simon Willison":"https://simonwillison.net/atom/everything/",
    "Latent Space":"https://www.latent.space/feed",
    "Meta":"https://about.fb.com/news/feed/",
    **{name:"https://news.google.com/rss/search?q=site%3A"+domain+"+when%3A1d&hl=en-US&gl=US&ceid=US:en"
       for name,domain in {"xAI":"x.ai/news","Mistral":"mistral.ai/news","DeepSeek":"api-docs.deepseek.com/news",
                           "Cursor News":"cursor.com/changelog","Windsurf News":"windsurf.com/changelog",
                           "Meta AI":"ai.meta.com/blog","Product Hunt AI":"producthunt.com+AI"}.items()}
}
SPECIAL = ("GitHub Trending","Hugging Face Papers","MCP Registry")
AI = re.compile(r"\b(ai|artificial intelligence|ml|llms?|gpt\w*|claude|anthropic|openai|agents?|agentic|mcp|gemini|inference|gpu|deepseek|rag|transformers?|embedding[s]?|multimodal|ollama|copilot|machine learning|pytorch|cuda|chatbot|diffusion|codex|l[la]ama|qwen|generative|neural|langchain)\b",re.I)
GENERAL = {"Product Hunt","Google Cloud","Cloudflare","Vercel","Lobsters","Meta","GitHub Trending","Microsoft","AWS","NVIDIA","Simon Willison"}

def special(name,start,end,read,clean):
    if name=="GitHub Trending":
        body=read("https://github.com/trending?since=daily").decode()
        articles=re.findall(r"<article\b.*?</article>",body,re.S)
        if not articles:
            raise ValueError("Trending sin artículos")
        for block in articles:
            repo=re.search(r'<h2\b.*?href="/([\w.-]+/[\w.-]+)"',block,re.S)
            desc=re.search(r"<p\b.*?</p>",block,re.S)
            stars=re.search(r"([\d,]+) stars? today",clean(block))
            if repo:
                label=(stars[1]+" estrellas hoy. ") if stars else ""
                yield "https://github.com/"+repo[1],repo[1],label+(clean(desc[0]) if desc else "")
    elif name=="Hugging Face Papers":
        for entry in json.loads(read("https://huggingface.co/api/daily_papers")):
            paper=entry["paper"]
            if start<=dt.datetime.fromisoformat(entry.get("publishedAt") or paper["publishedAt"])<=end:
                yield "https://huggingface.co/papers/"+paper["id"],paper["title"],f'{paper.get("upvotes",0)} votos. '+paper.get("summary","")
    elif name=="MCP Registry":
        url="https://registry.modelcontextprotocol.io/v0.1/servers?version=latest&limit=100&updated_since="+start.strftime("%Y-%m-%dT%H:%M:%SZ")
        for entry in json.loads(read(url))["servers"]:
            server=entry["server"]
            meta=entry["_meta"]["io.modelcontextprotocol.registry/official"]
            if meta["status"]!="active" or not start<=dt.datetime.fromisoformat(meta["updatedAt"])<=end:
                continue
            repo=server.get("repository",{}).get("url")
            if repo:
                yield repo,server["name"],"MCP actualizado. "+server.get("description","")

def canonical(url):
    parts=urlsplit(url)
    if parts.scheme!="https" or not parts.hostname or parts.username:
        return ""
    params=[(k,v) for k,v in parse_qsl(parts.query) if not k.startswith("utm_") and k not in ("fbclid","gclid")]
    path=parts.path.rstrip("/")
    if parts.hostname=="github.com":
        path=path.removesuffix(".git").lower()
    return urlunsplit(("https",parts.netloc.lower(),path,urlencode(params),""))

def shortlist(names,groups,seen,clean):
    used={canonical(url) for url in seen}
    titles=set()
    ranked=[]
    for name,group in zip(names,groups):
        candidates=[]
        for url,title,summary in group:
            if not url or not title:
                continue
            title,summary=clean(title),clean(summary)
            terms=set(AI.findall((title+" "+summary[:300]).lower()))
            if name in GENERAL and not terms:
                continue
            if name=="Ollama":
                title="Ollama "+title
            score=min(3,len(terms))+2*bool(AI.search(title))
            if name in SPECIAL or name=="GitHub":
                score+=2
            candidates.append((score,[name,title[:105],summary[:165],url]))
        ranked.append(sorted(candidates,key=lambda x:-x[0]))
    result=[]
    for depth in range(6):
        batch=sorted((g[depth] for g in ranked if len(g)>depth),key=lambda x:-x[0])
        for _,row in batch:
            key=canonical(row[3])
            title=re.sub(r"[^\w]+","",row[1].casefold())
            if not key or key in used or not title or title in titles:
                continue
            used.add(key)
            titles.add(title)
            result.append(row)
            if len(result)==32:
                return result
    return result
