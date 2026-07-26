from setuptools import setup

setup(
    name="baidu-search",
    version="1.0.0",
    author="baidu-search",
    description="百度搜索数据抓取工具",
    py_modules=["search_scraper"],
    install_requires=[
        "playwright>=1.40.0",
        "fastapi>=0.100.0",
        "uvicorn>=0.20.0",
        "pydantic>=2.0.0",
    ],
)