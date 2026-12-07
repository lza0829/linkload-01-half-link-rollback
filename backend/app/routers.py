from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app import service

api = APIRouter(prefix="/api")


class 目标体(BaseModel):
    件名: str = Field(default="boot.o")


class 维护体(BaseModel):
    主: str = Field(default="ops")
    值: str = Field(default="1")


# ---------------------------------------------------------------- 读口

@api.get("/链况览")
def 链况览():
    return service.链况览()


@api.get("/链眉栏")
def 链眉栏():
    return service.链眉栏()


@api.get("/朝榜")
def 朝榜():
    return service.朝榜()


@api.get("/列表/{name}")
def 列表(name: str):
    return service.列表(name)


@api.get("/链核位")
def 链核位():
    return service.链核位()


@api.get("/读砍半证")
def 读砍半证(件号: str | None = None):
    return service.读砍半证(件号)


@api.get("/导砍半世代")
def 导砍半世代(件号: str | None = None):
    return service.导砍半世代(件号)


@api.get("/半截自检")
def 半截自检():
    return service.半截自检()


@api.get("/半截事件")
def 半截事件():
    return service.半截事件()


# ---------------------------------------------------------------- 链面 / 归并

@api.post("/链面清匣")
def 链面清匣():
    return service.链面清匣()


@api.post("/纳入目标件")
def 纳入目标件(body: 目标体):
    return service.纳入目标件(body.件名)


@api.post("/归并符号")
def 归并符号():
    return service.归并符号()


@api.post("/归并写中断")
def 归并写中断():
    return service.归并写中断()


@api.post("/回滚半截链装")
def 回滚半截链装():
    return service.回滚半截链装()


@api.post("/半写清残")
def 半写清残():
    return service.半写清残()


@api.post("/断点自检")
def 断点自检():
    return service.断点自检()


# ---------------------------------------------------------------- 装载

@api.post("/写重定位")
def 写重定位():
    return service.写重定位()


@api.post("/落盘映像")
def 落盘映像():
    return service.落盘映像()


@api.post("/钉段映轨")
def 钉段映轨():
    return service.钉段映轨()


@api.post("/抽装载谱")
def 抽装载谱():
    return service.抽装载谱()


@api.post("/打半截链票")
def 打半截链票():
    return service.打半截链票()


@api.post("/维护冻链")
def 维护冻链(body: 维护体):
    return service.维护冻链(body.主, body.值)
