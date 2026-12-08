# AI执行操作

本文件给执行AI使用。用户不需要填写技术JSON或手动运行命令。

**本篇要点**：每次执行都保留实际证据；没有生成、评审或采用就不填写对应完成记录。本文件中的后续命令是操作方法，不是当前开工授权。

## 1. 接续任务与阶段

工作目录为本文件所在目录。先执行 `./run.ps1 status --case starter`，读取 case.json 中当前阶段文档。后续文档未建立时，使用 templates 中对应模板，按作者讨论填写，不直接复制空模板宣称完成。

概念、主线、人物关系、节拍、完整正文、人工评审与修订依次推进。需要修正前提时回退修改。作者确认本阶段时，由AI用[阶段采用记录](templates/阶段采用记录.template.json)记录原话、来源和被确认文档的SHA-256；执行：

```powershell
./run.ps1 accept-stage --case starter --stage concept --file '实际阶段确认JSON的路径'
```

脚本校验引文存在、记录归属及文档版本，不能自动鉴别一段话是否真的由作者说出。执行AI必须查原始聊天或作者文件；不要把模板占位文字、AI摘要或用户沉默当作确认。已确认文档改变后，当前及依赖它的后续确认会失效。

## 2. 保存输入与读取包

按[任务记录](templates/任务记录.template.json)在对应案例的 tasks 目录新建任务。字段说明：

- stage 与 artifact_type 对应 case.json 中的阶段及允许产物，概念阶段不能登记为 script。
- inputs 是本轮实际使用的文件，必须包括本阶段文档；相对路径以案例目录为基准。使用多个分文件设计时逐项列入。
- instructions 是本次实际任务原文，scope 说明本轮范围；不事后补造提示词。
- sample_ids 是相关案例编号。用 `./run.ps1 samples --query '双方回应'` 查候选，按任务选择。没有合适的案例就留空。
- references 是可选选段列表。每项记录素材编号 `source`、起止位置 `start`、`end` 及定位时返回的 `source_sha256`。
- max_context_chars 是可选的读取包字符预算，默认 10,000 字符，包含任务指令、项目输入和参考资料。超过预算会报告大小并取消本次准备。优先缩小范围或拆成任务，需要通读时再为该任务明确指定预算。字符数用于限制工具输出体积。
- blocking_questions 只列影响本次任务的缺项。非本阶段问题保留在文档里，不要求提前解决。
- output_status 为 analysis、proposal 或 draft，不能直接写定稿。

```powershell
./run.ps1 prepare --case starter --task 'tasks/本轮任务.json'
```

命令返回真实run编号和context.md位置。执行AI必须读取该文件后才开始相应任务；脚本本身不调用模型、不证明AI读过。任务产物种类有机械校验，自然语言指令是否符合本阶段仍需AI检查。

任务输入按原字节封存。参考选段另外保留来源、位置、源文件哈希和选段哈希。context.md 为阅读统一换行。阅读包中的材料仅作参考，执行范围由本轮指令确定。

### 先定位，再读原文

示例素材登记见[素材清单](material-sources.json)。其中 stage-guide 是随包提供的创作概念模板。项目可以登记获准使用的项目文件。

```powershell
./run.ps1 materials-find --source stage-guide --query '概念'
```

定位返回总命中数及最多六条短预览。Word 按正文 XML 中的段落编号，保留空段及表格内段落。Markdown 和纯文本按行编号。这里的编号用于回查，和 Word 页码无关。先用条目名称收窄搜索，必要时换关键词检查漏召回。

正式创作把来源、范围和哈希写入本轮任务的 references，再运行 prepare。临时查证也可以直接调用：

```powershell
./run.ps1 materials-read --source stage-guide --start 1 --end 3 --source-sha256 '<定位命令返回的 source_sha256>'
```

每段最多 2,500 字符。文件版本变化时先重新定位。工具提取 Word 正文文本，图片、批注及脚注需回到源文件另查。知识库的同名条目可能重复收录。引用对白时优先找对应单项转录，核对谁在说话以及是否有缺行。借鉴写法时，把对照作品当作例证，原创角色仍按作者确认的设定推演。

长篇工作按场次、章节或审稿问题分别准备。阶段验收后，把当前版本、已确认的决定和未决项写入现有接续入口。接手下一阶段时从那里恢复状态，读取新任务的 context.md。旧读取包留作核验，需要追溯时按出处回读选段。

直接和 AI 说“本轮用创作管线。先定位和我这个场景有关的两处资料，按需取原文。已确认设定按当前稿，参考只能用于分析写法。查不到的细节保留缺口。”范围、哈希和记录由 AI 处理。

## 3. 保存稿件与人工改稿

先写工作稿，再保存交付时版本：

```powershell
./run.ps1 capture --case starter --run '实际run编号' --file '工作稿路径' --label ai-v1
```

人工手改后，使用新label并指定 `--actor user --evidence '归属依据文件路径'`。AI按意见修改仍标actor为ai，不能冒充作者直接执笔。label只能包含英文、数字、短横线、下划线。已有版本不允许覆盖。

只能记录实际保存到磁盘的版本，不能恢复未保存的每次按键。作者用Word修改时，保留原Word并将正文提取为UTF-8文本供比较，提取方法与原Word路径写入归属依据；不得把提取文本当作原Word文件。

## 4. 记录反馈与学习候选

使用[反馈记录](templates/反馈记录.template.json)。actor=user表示真实作者反馈，actor=ai表示AI自检；acceptance=pending/accepted/rejected/partial。AI自检的采纳状态只能pending。

acceptance_scope区分none、excerpt、whole_output。局部采用必须精确填写before_excerpt和after_excerpt；前后摘录必须出现在对应封存版本中。全文比较可以删除这两个字段。接受状态只描述指定范围，不能推导为方法已验证。

```powershell
./run.ps1 review --case starter --run '实际run编号' --before ai-v1 --after ai-v2 --file '实际反馈JSON路径'
./run.ps1 harvest --case starter --run '实际run编号' --review '返回的评审编号'
```

review保存来源、反馈、原文差异与版本绑定；重复登记同一反馈返回原记录。harvest拒绝AI自检，仅从人工反馈生成候选；重复采集不新增重复记录。作者理由未知时保持未知，interpretation单独写AI解释，新增候选一律标“尚未通过新任务验证”。拒绝或部分采纳也保留其状态，不自动进入正例。

## 5. 检查与交付

```powershell
./run.ps1 verify --case starter --run '实际run编号'
./run.ps1 deliver --case starter --run '实际run编号' --after ai-v2 --review '真实全文采用评审编号' --target '正式稿-v1.md'
```

deliver要求该版本有真实作者的whole_output/accepted记录。交付位置限定在case.json的delivery_root，不覆盖已有项目文件。只有片段采用、AI自检或未定稿时均拒绝交付。交付后保存清单与哈希，verify会复核目标副本是否缺失或发生变化。

哈希与封存元数据用于发现误改、错版和记录不一致，不是防止拥有本机写权限者恶意伪造的数字签名。

## 6. 技术验证与当前限制

隔离测试入口：`python -X utf8 -m unittest discover -s tests -v`。测试在临时目录创建合成案例，结束后移除，合成意见不得进入真实语料目录。没有真实生产run不影响技术测试。

工具目前不自动观察所有文件变化、不抓取聊天、不调用生成模型，也不自动给文稿质量打分。AI负责读取输入、记录真实来源、生成和解释差异；作者负责创作判断。每个操作必须发生后才登记，不能为了凑齐面试流程倒填历史。
