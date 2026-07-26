import asyncio
import json
import sys
import urllib.parse
from typing import Optional, Literal, List
from datetime import datetime

from playwright.async_api import async_playwright, Browser, Page

try:
    from fastapi import FastAPI, Query, HTTPException
    from pydantic import BaseModel
    HAS_FASTAPI = True
except ImportError:
    HAS_FASTAPI = False

ENGINE = "baidu"

class SearchResult(BaseModel):
    engine: str
    title: str
    url: str
    summary: str
    timestamp: str

class SearchRequest(BaseModel):
    query: str
    max_results: int = 5
    time_range: Optional[Literal["day", "week", "month", "year"]] = None

class SearchResponse(BaseModel):
    success: bool
    message: str
    total_results: int
    query: str
    engine: str
    results: List[SearchResult]
    timestamp: str

async def create_browser(p) -> Browser:
    return await p.chromium.launch(
        headless=True,
        args=[
            "--disable-blink-features=AutomationControlled",
            "--disable-web-security",
            "--no-sandbox",
            "--disable-setuid-sandbox",
            "--disable-features=IsolateOrigins,site-per-process",
            "--window-size=1920,1080",
        ]
    )

async def create_page(browser: Browser, locale="zh-CN") -> Page:
    context = await browser.new_context(
        user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        viewport={"width": 1920, "height": 1080},
        locale=locale,
        timezone_id="Asia/Shanghai",
    )
    
    await context.add_init_script("""
        Object.defineProperty(navigator, 'webdriver', {
            get: () => undefined
        });
        Object.defineProperty(navigator, 'plugins', {
            get: () => [1, 2, 3, 4, 5]
        });
        Object.defineProperty(navigator, 'languages', {
            get: () => ['zh-CN', 'zh', 'en-US', 'en']
        });
        Object.defineProperty(navigator, 'platform', {
            get: () => 'Win32'
        });
        Object.defineProperty(navigator, 'deviceMemory', {
            get: () => 8
        });
    """)
    
    return await context.new_page()

def retry_on_failure(max_retries=2, delay=2):
    def decorator(func):
        async def wrapper(*args, **kwargs):
            for attempt in range(max_retries + 1):
                try:
                    return await func(*args, **kwargs)
                except Exception as e:
                    if attempt < max_retries:
                        print(f"{func.__name__} 第 {attempt + 1} 次尝试失败，{delay}秒后重试: {e}")
                        await asyncio.sleep(delay)
            print(f"{func.__name__} 重试 {max_retries} 次后仍然失败")
            return []
        return wrapper
    return decorator

@retry_on_failure(max_retries=2, delay=2)
async def search_baidu(query, max_results=10, time_range=None):
    results = []
    page_num = 0
    results_per_page = 10
    
    async with async_playwright() as p:
        browser = await create_browser(p)
        page = await create_page(browser)
        
        try:
            base_url = f"https://www.baidu.com/s?wd={urllib.parse.quote(query)}"
            if time_range:
                time_map = {"day": "1", "week": "7", "month": "30", "year": "365"}
                base_url += f"&gpc=stf={time_map.get(time_range, '')},stftype=2"
            
            while len(results) < max_results:
                url = f"{base_url}&pn={page_num * results_per_page}"
                await page.goto(url, timeout=30000, wait_until="domcontentloaded")
                await page.wait_for_timeout(3000)
                
                search_results = await page.query_selector_all(".result")
                if not search_results:
                    break
                
                remaining = max_results - len(results)
                for i, result in enumerate(search_results[:remaining]):
                    try:
                        title_elem = await result.query_selector("h3")
                        link_elem = await result.query_selector("a")
                        
                        content_selectors = [".summary-text_15QGa", ".c-abstract", ".abstract", ".content", "p"]
                        content_elem = None
                        for selector in content_selectors:
                            content_elem = await result.query_selector(selector)
                            if content_elem:
                                break
                        
                        if title_elem and link_elem:
                            title = await title_elem.inner_text()
                            raw_link = await link_elem.get_attribute("href")
                            content = await content_elem.inner_text() if content_elem else ""
                            
                            results.append({
                                "engine": "baidu",
                                "title": title,
                                "url": raw_link,
                                "summary": content.strip(),
                                "timestamp": datetime.now().isoformat()
                            })
                    except Exception:
                        continue
                
                page_num += 1
                if len(search_results) == 0:
                    break
                
        except Exception as e:
            print(f"百度搜索失败: {e}")
            raise
        finally:
            await browser.close()
    
    return results

async def baidu_search(
    query: str,
    max_results: int = 10,
    time_range: str = None
) -> dict:
    try:
        results = await search_baidu(query, max_results, time_range)
        
        return {
            "success": True,
            "message": f"成功获取 {len(results)} 条结果",
            "total_results": len(results),
            "query": query,
            "engine": ENGINE,
            "results": results,
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        return {
            "success": False,
            "message": f"搜索失败: {str(e)}",
            "total_results": 0,
            "query": query,
            "engine": ENGINE,
            "results": [],
            "timestamp": datetime.now().isoformat()
        }

async def main():
    query = "python教程"
    print(f"搜索关键词: {query}")
    
    result = await baidu_search(query)
    
    print("\n" + "=" * 60)
    print(f"\n{ENGINE}搜索结果 ({len(result['results'])} 条)")
    print("-" * 60)
    for i, r in enumerate(result["results"], 1):
        print(f"\n{i}. {r['title']}")
        print(f"   {r['url']}")
        if r['summary']:
            print(f"   {r['summary'][:100]}...")
    
    with open("search_results.json", "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(f"\n结果已保存到 search_results.json")

if HAS_FASTAPI:
    app = FastAPI(title="百度搜索API", version="1.0.0")
    
    @app.get("/search", response_model=SearchResponse, summary="百度搜索接口(GET)")
    async def search_get(
        query: str = Query(..., description="搜索关键词"),
        max_results: int = Query(10, ge=1, le=100, description="最大结果数(建议不超过50)"),
        time_range: Optional[str] = Query(None, description="时间范围: day, week, month, year")
    ):
        if not query:
            raise HTTPException(status_code=400, detail="关键词不能为空")
        return await baidu_search(query, max_results, time_range)
    
    @app.post("/search", response_model=SearchResponse, summary="百度搜索接口(POST)")
    async def search_post(request: SearchRequest):
        if not request.query:
            raise HTTPException(status_code=400, detail="关键词不能为空")
        return await baidu_search(
            request.query,
            request.max_results,
            request.time_range
        )
    
    @app.get("/engine", summary="获取当前搜索引擎")
    async def get_engine():
        return {"engine": ENGINE}

if __name__ == "__main__":
    if "--cli" in sys.argv:
        asyncio.run(main())
    elif HAS_FASTAPI:
        import uvicorn
        uvicorn.run("search_scraper:app", host="0.0.0.0", port=8000, reload=False)
    else:
        asyncio.run(main())