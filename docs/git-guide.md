# 仓库与提交说明

课程要求把源程序提交到 GitHub，由组长创建仓库并邀请组员共同提交，团队协作与
工作量通过提交信息体现。下面是从零开始到提交纸质材料之前的操作顺序。

## 1 在本地把代码变成提交历史

仓库已经在本地初始化并提交，可直接查看：

```bash
git log --oneline
git log --stat -1
```

如需把作者信息改成本组成员，可在提交前设置：

```bash
git config user.name "组员姓名"
git config user.email "学号@学校邮箱"
```

## 2 推送到 GitHub

```bash
# 组长在 GitHub 新建空仓库（不要勾选 README），拿到地址后：
git remote add origin https://github.com/<组长账号>/pyevo.git
git branch -M main
git push -u origin main
```

## 3 邀请组员并分工作业

在 GitHub 仓库的 Settings → Collaborators 中邀请组员，组员接受邀请后：

```bash
git clone https://github.com/<组长账号>/pyevo.git
cd pyevo
python -m pip install -r requirements.txt
```

建议把后续工作拆成独立分支，提交信息写清"改了什么、为什么改"：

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
- 仓库保持公开可访问，README 中写清组员姓名与分工；
- 截止时间在元旦前。
