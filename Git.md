#SSH 密钥#
	*** 生成密钥,提示保存位置时直接回车；可以设置一个密码，也可以回车留空
	ssh-keygen -t ed25519 -C "备注，比如ubuntu-mac"
	查看公钥，把输出的整行复制到
	GitHub → Settings → SSH and GPG keys → New SSH key：
	cat ~/.ssh/id_ed25519.pub
	测试连接，看到 Hi 用户名! 就说明成功：
	ssh -T git@github.com ***
	
	*** 先确认有哪些密钥
	ls -la ~/.ssh
	rm ~/.ssh/[]  ~/.ssh/[].pub ***

#把本地文件夹上传到新仓库#
	*** 先在 GitHub 网页上新建一个空仓库，不要勾选 README 
	    打开终端
	    cd ~/[repository] 
	    git init
	    git add .
	    git commit -m "first commit"
	    git remote add origin git@github.com:你的用户名/Learning.git
	    git push -u origin main
	    第一次 push 加了 -u，以后直接用 git push 就行。***

#Git日常使用#
命令				作用
git status			查看哪些文件被修改、新增或删除（最常用）
git diff			查看具体改了哪些内容
git add 文件名 / git add .	把修改加入暂存区（单个文件 / 全部）
git commit -m "说明"		提交一个版本
git push			上传到 GitHub
git pull			从 GitHub 拉取最新内容（在别的电脑改过时用）
git log --oneline		查看提交历史
git clone git@github.com	把仓库下载到本地
git remote -v			查看关联的远程地址
最常用 git add ./ git commit -m ""/ git push 

撤销和修正
命令					作用
git restore 文件名			放弃某个文件还没 add 的修改（改动会丢失）
git restore --staged 文件名		把文件移出暂存区，修改本身保留
git commit --amend -m "新说明"		修改最近一次提交的说明（只用于还没 push 的提交）
git reset --soft HEAD~1			撤销最近一次提交，修改仍保留在暂存区
git remote set-url origin 新地址	远程地址填错时修改
git rm --cached 文件名			停止跟踪某个文件，但不删除本地文件（配合 .gitignore 使用）

分支
命令			作用
git branch		查看分支
git switch -c 新分支	创建并切换到新分支
git switch main		切回 main
git merge 分支名	把某个分支合并到当前分支
