# BOSS 同源搜索兜底

当 BOSS 正常搜索结果页出现空白、`about:blank`、回跳首页或列表不渲染时，使用同一登录浏览器中的 BOSS 同源只读接口继续自动搜索。不要改用终端 `curl`，不要复制 Cookie，也不要把登录信息带出当前浏览器。

## 搜索

在 IAB/Browser Use 后台临时标签中直接打开：

```text
https://www.zhipin.com/wapi/zpgeek/search/joblist.json?scene=1&query={URL编码关键词}&city={城市代码}&experience=&payType=&partTime=&degree=&industry=&scale=&stage=&position=&jobType=&salary=&multiBusinessDistrict=&multiSubway=&page=1&pageSize=30
```

杭州城市代码为 `101210100`。其他城市代码从当前 BOSS 城市 URL 或页面选择器读取，不要猜。

页面正文应为 JSON。读取 `zpData.jobList`，不要用截图或 OCR。常用字段：

- `jobName`：岗位名称；
- `brandName`：公司；
- `salaryDesc`：薪资；
- `cityName`、`areaDistrict`：城市和区域；
- `jobExperience`：经验要求；
- `jobDegree`：学历；
- `jobType`：`0` 通常为全职，`4`/`5` 常见为实习或其他类型，必须核实；
- `jobValidStatus`：必须为有效招聘状态；
- `skills`：岗位标签；
- `encryptJobId`：拼最终 BOSS 详情链接；
- `securityId`：读取岗位详情接口。

最终用户链接必须构造为：

```text
https://www.zhipin.com/job_detail/{encryptJobId}.html
```

## 岗位详情

对通过卡片初筛的候选，在同一个临时标签中打开：

```text
https://www.zhipin.com/wapi/zpgeek/job/detail.json?securityId={URL编码securityId}
```

读取 `zpData.jobInfo`：

- `postDescription`：完整 JD；
- `experienceName`、`degreeName`：再次核对硬条件；
- `jobType`、`jobStatusDesc`：必须为全职且在招；
- `salaryDesc`、`locationName`：再次核对薪资和城市；
- `brandComInfo.brandName`：公司名交叉核对。

JS 环境不支持 `fetch` 时，直接导航到上述 JSON URL，再读取 `body.innerText` 并解析 JSON。不要在页面上下文中注入 Cookie，也不要调用写操作接口。

## 自动筛选顺序

1. 岗位有效性：`code == 0`、`jobValidStatus == 1`、详情 `invalidStatus == false`；
2. 城市与工作类型：城市匹配，`jobType == 0`，排除实习/兼职；
3. 应届/经验：按用户硬条件过滤，`1-3年` 不得进入“应届/经验不限”结果；
4. 薪资：按用户底线过滤，“7-11K”不满足“10K 以上”；
5. 销售属性：标题、JD、skills 明确以电话、拓客、提成或强 BD 为主时排除；
6. 任务匹配：从完整 JD 中抽取 3–5 项核心职责，再与简历证据对应；
7. 只打开并核验最靠前的 3–5 个候选，拿到 3 个合格岗位即可先生成报告。

## 失败边界

- 接口返回验证码、安全校验、非 JSON 或 `code != 0` 时最多重试一次；
- 仍失败就停止，不循环改写 URL，不连续创建标签；
- 中间 JSON 标签只用于读取，完成后关闭；
- 不自动投递、不私信、不修改 BOSS 账号数据。

## 已实际验证

在 2026-12-16 的登录态 IAB 会话中，该接口可返回杭州“AI产品运营”“AI增长运营”真实岗位，并可通过详情接口核验 `postDescription`、经验、薪资、公司和招聘状态。验证时自动取出的 3 个岗位均生成了 `zhipin.com/job_detail/...` 链接。
