# 仓库与提交说明

课程要求把源程序提交到 GitHub，团队协作与工作量通过提交信息体现。本作业为个人独立完成，
下面是从零开始到提交纸质材料之前的操作顺序。

## 1 把作者信息改成你自己

仓库已经在本地初始化，共 13 个提交。提交作者目前是占位身份 `PyEvo 小组`，第一次推送前
建议先改成你自己的姓名与邮箱，这样 GitHub 上的提交记录会挂在你的账号下。

```bash
git config user.name "你的姓名"
git config user.email "你的邮箱"
```

已有的 13 个提交如需一并改写作者（Git Bash 中执行，改写后提交号会变化）：

```bash
git filter-branch -f --env-filter '
export GIT_AUTHOR_NAME="你的姓名"
export GIT_AUTHOR_EMAIL="你的邮箱"
export GIT_COMMITTER_NAME="你的姓名"
export GIT_COMMITTER_EMAIL="你的邮箱"
' -- --all
```

## 2 推送到 GitHub

```bash
# 在 GitHub 新建空仓库（不要勾选 README），拿到地址后：
git remote add origin https://github.com/<你的账号>/pyevo.git
git branch -M main
git push -u origin main
```

## 3 后续改动的提交习惯

提交信息写清“改了什么、为什么改”，前缀按类型区分，评审时一眼能看出工作量分布：

```bash
git checkout -b feat/rule-severity
# 修改代码
python -m pytest -q
git add -A
git commit -m "feat(rules): 为规则表增加等级字段并同步 CLI 输出"
git push -u origin feat/rule-severity
```

## 4 提交前的自检

```bash
python -m pytest -q                 # 34 个用例应全部通过
python -m pyevo scan pyevo          # 扫描工具自身，确认无解析失败
python -m pyevo history ../.work/repos/click --max-versions 4 --strategy tags --out /tmp/try
```

## 5 交作业

- 电子版文档发助教邮箱，纸质版打印提交；
- 仓库保持公开可访问，README 中写清作者姓名与完成情况；
- 论文封面填好姓名、学号，完成方式一栏保留“个人独立完成”；
- 截止时间在元旦前。
