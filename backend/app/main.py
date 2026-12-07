from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import seed

app = FastAPI(title="链装", version="0.1.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


@app.on_event("startup")
def _启动():
    seed.初始化库()
    # 硬掐断残留在库里（链装中标记）不自动收口：显式读残/回滚才动它，
    # 因为残态权威怎么钉是运维的选择，不能被启动悄悄代选。


from app.routers import api  # noqa: E402  (路由最后挂)

app.include_router(api)
