#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Doc-Harness contributors
# SPDX-License-Identifier: Apache-2.0
"""中文技术文档 AI 味 / 模板化风险扫描器（v2）。

与 v1 的差异：
- 直接读取 docx / md / txt / html，保留标题、列表、表格、提纲标注等块类型。
- 段落边界按块识别，不再把整篇 docx 误判为一段。
- 区分“硬套话”和“软性抽象词”，对技术术语、具体搭配、引用、标题做上下文抑制。
- 覆盖 L1 词汇、L2 句式、L3 结构、L4 认知、D 文档级五层，并给出正向质量分数。
- 输出可解释的命中上下文，而不是只给一个不可解释的“AI 分”。
- 明确声明：这是编辑诊断工具，不是作者身份检测器。

用法：
    python3 scan_ai_tells.py <文件> [--json] [--genre auto|whitepaper|architecture|proposal|report|weekly|minutes|email|summary|academic|prd|standard]
    python3 scan_ai_tells.py <文件> --explain
    python3 scan_ai_tells.py <文件> --baseline baseline.json
"""

from __future__ import annotations

import argparse
import json
import math
import re
import statistics
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Iterable

try:
    from .extract_text import extract as extract_document
except Exception:  # pragma: no cover - 允许脚本单独拷走使用
    extract_document = None


# ---------------------------------------------------------------------------
# 词表与模式库
# ---------------------------------------------------------------------------

# 硬套话：几乎不承载信息，正常技术文档中也很少有必要使用。
HARD_BANNED = [
    "赋能", "打造", "助力", "抓手", "底层逻辑", "组合拳", "新赛道", "制高点",
    "里程碑", "标志性", "历史性", "划时代", "新篇章", "新台阶", "新格局",
    "高光时刻", "未来可期", "重要现实意义", "深远意义", "让我们",
    "按下加速键", "插上翅膀", "最后一公里", "深水区", "无人区", "飞轮",
    "第一性原理", "降维打击", "遥遥领先", "行业标杆", "梦想之选",
]

# 软性抽象词：有真实语义，也可能是空话。命中后按上下文降级。
SOFT_ABSTRACT = [
    "生态", "体系", "机制", "路径", "维度", "格局", "效能", "链路", "能力",
    "竞争力", "框架", "模式", "要素", "动能", "能级", "范式", "矩阵",
    "闭环", "沉淀", "复用", "解耦", "抽象", "对齐", "涌现", "跃迁",
    "持续", "显著", "全面", "深入", "系统", "科学", "优质", "丰富", "充分",
    "稳定", "可靠", "先进", "成熟", "合理", "良好", "快速", "大幅",
    "进一步", "不断", "切实", "着力", "大力", "加强", "强化", "优化",
    "提升", "完善", "构建", "建设", "建立", "形成", "深化", "落实",
    "聚焦", "围绕", "统筹", "整合", "支撑", "引领", "驱动", "保障",
    "满足", "解决", "实现", "开展", "实施", "推动", "推进", "促进",
]

# 真正接近“术语”的搭配：软性词出现在这些搭配里时不按空话计数。
TECH_COMPOUNDS = [
    "生态系统", "技术生态", "产业生态", "开源生态", "应用生态", "商业生态",
    "体系结构", "操作系统体系", "技术体系", "标准体系", "安全体系", "治理体系",
    "调度机制", "缓存机制", "安全机制", "实现机制", "运行机制", "协作机制",
    "技术路径", "演进路径", "实现路径", "迁移路径", "调用链路", "数据链路",
    "能力模型", "安全能力", "技术能力", "系统能力", "平台能力",
    "技术框架", "参考框架", "模型框架", "智能体框架", "开发框架", "应用框架",
    "部署模式", "运行模式", "服务模式", "商业模式", "技术模式", "开发模式",
    "设计模式", "架构模式", "协作模式", "治理模式", "工作模式", "思维模式",
    "模式明确", "模式清晰", "模式固定",
    "系统架构", "软件架构", "硬件架构", "操作系统", "文件系统", "分布式系统",
    "业务系统", "应用系统", "平台系统", "管理信息系统", "嵌入式系统",
    "模块化", "微服务", "分布式", "资源调度", "任务调度", "内存管理",
    "权限管理", "生命周期管理", "持续集成", "持续交付", "持续部署",
    "稳定性", "可靠性", "可用性", "性能优化", "代码优化", "查询优化",
    "构建系统", "建设周期", "抽象层", "抽象接口", "系统调用", "能力开放",
    "开放能力", "构建一层", "构建一套", "构建一个", "构建一组",
    "形成一层", "形成一套", "形成一个", "形成一组",
    "新驱动", "驱动程序", "驱动开发", "驱动 API", "驱动接口", "驱动迁移",
]


# 常见空泛并列项：用于识别“高效、稳定、可靠”这类三段式/四字排比。
EMPTY_PARALLEL_WORDS = {
    "高效", "稳定", "可靠", "创新", "协同", "开放", "全面", "深入", "系统",
    "科学", "优质", "丰富", "显著", "充分", "快速", "大幅", "持续", "不断",
    "精准", "智能", "绿色", "低碳", "安全", "可控", "灵活", "便捷", "高效",
    "易用", "可扩展", "可维护", "高性能", "高质量", "低成本", "可持续",
    "赋能", "融合", "共享", "共赢", "领先", "卓越", "极致", "敏捷",
}

# 具体组件/机制/交付物：用于具体度评分，避免只数数字。
CONCRETE_COMPONENT_RE = re.compile(
    r"(?:目录|通道|协议|接口|网关|代理|检查点|快照|隔离|配额|预算|计量|路由|"
    r"编排|调度器|注册中心|配置中心|审计日志|签名|版本|依赖|门禁|熔断|限流|"
    r"灰度|回滚|压测|工单|基线|指标|看板|告警|日志|链路追踪|缓存|队列|索引|"
    r"事务|锁|线程池|连接池|容器|镜像|编排文件|部署脚本|测试用例|回归测试|"
    r"数据集|标注|样本|特征|参数|权重|推理|训练|微调|蒸馏|量化|算子|内核|"
    r"驱动|固件|文件系统|虚拟化|沙箱|权限|角色|策略|规则|流程|状态机|"
    r"数据流|控制流|调用链|拓扑|节点|集群|分片|副本|一致性|容灾|备份)"
)

# 分节级必需件：用于 2.4 这种“章内小节”的体裁适配，不按整篇白皮书要求。
SECTION_ELEMENTS = {
    "whitepaper": {
        "问题/障碍": ["问题", "障碍", "挑战", "壁垒", "成本", "瓶颈"],
        "机制/方案": ["机制", "方案", "通过", "以", "统一", "标准", "适配"],
        "价值/结果": ["价值", "降低", "提升", "减少", "改善", "效率"],
        "指标/边界": ["指标", "衡量", "口径", "前提", "边界", "条件", "不适用"],
    },
    "architecture": {
        "目标/约束": ["目标", "约束", "需求", "前提"],
        "组件/职责": ["组件", "模块", "服务", "职责"],
        "接口/数据流": ["接口", "数据流", "协议", "调用"],
        "机制/容灾": ["机制", "容错", "容灾", "扩展", "性能"],
    },
    "proposal": {
        "问题": ["问题", "现状", "瓶颈"],
        "方案/对比": ["方案", "对比", "备选"],
        "取舍/风险": ["取舍", "风险", "代价", "限制"],
        "计划": ["计划", "阶段", "排期"],
    },
}

TRANSITION_WORDS = [
    "首先", "其次", "再次", "最后", "此外", "另外", "与此同时",
    "值得注意的是", "需要指出的是", "不可否认", "综上所述", "归根结底",
    "由此可见", "总而言之", "换言之", "简而言之", "如前所述",
    "从某种意义上说", "从某种程度上说", "一般来说", "通常来说",
    "需要强调的是", "需要说明的是", "更重要的是", "归根到底",
]

VAGUE_ATTRIBUTION = [
    "相关研究表明", "专家指出", "业内人士认为", "有数据显示", "据悉",
    "据了解", "有关部门", "相关单位", "部分企业", "一些场景",
    "某些情况下", "大多数用户", "业界普遍认为", "众所周知",
    "不少企业", "很多团队", "大量实践表明", "事实证明",
]

BOOSTER_WORDS = [
    "无疑", "必然", "势必", "必将", "一定会", "彻底", "完全", "极度",
    "前所未有", "史无前例", "颠覆性", "革命性", "完美", "极致",
    "碾压", "秒杀", "吊打", "零缺陷", "百分之百", "绝对",
]

HEDGE_WORDS = [
    "可能", "也许", "或许", "大概", "似乎", "在一定程度上", "某种程度上",
    "相对而言", "一般来说", "通常", "往往", "大致", "基本上",
]

META_WORDS = [
    "笔者", "我们认为", "需要说明的是", "需要注意的是", "值得强调的是",
    "不难发现", "可以看出", "由此可见", "如前所述", "综上",
]

INFORMAL_WORDS = [
    "根子", "搞定", "靠谱", "挺", "啥", "事儿", "搞", "弄",
    "押注", "下注", "赌一把", "All in", "主战场", "阵地", "攻坚战",
    "冲锋", "桥头堡", "护城河", "天花板", "生态位", "风口", "赛道",
    "底盘", "一等公民", "全家桶", "干货", "痛点", "颗粒度",
    "推到极致", "秒杀", "吊打", "碾压",
]

TRANSLATIONESE = [
    "进行", "对于", "在", "方面", "被认为", "使得", "从而", "基于",
    "通过", "方式", "作为", "具有", "关于", "就", "而言", "过程中",
    "对", "所", "有着", "起到了", "成为了", "被视为", "被广泛认为",
]

# 翻译腔用组合模式判断，避免把单个“进行/对于”误报。
TRANSLATIONESE_PATTERNS = [
    (r"进行[^。！？；\n]{0,16}的(?:工作|过程|行为|活动|方式|结果|目标|要求|任务|管理|建设|优化|提升)", "进行……的……"),
    (r"对于[^。！？；\n]{0,20}而言", "对于……而言"),
    (r"在[^。！？；\n]{0,12}方面[，,](?:我们|要|应|需要|可以|必须|进一步|持续|不断|加强|提升|优化|完善|推进)", "在……方面，……"),
    (r"被认为是[^。！？；\n]{0,24}", "被认为是……"),
    (r"使得[^。！？；\n]{0,24}", "使得……"),
    (r"从而[^。！？；\n]{0,24}", "从而……"),
    (r"基于[^。！？；\n]{0,16}的", "基于……的"),
    (r"通过[^。！？；\n]{0,16}的方式", "通过……的方式"),
    (r"作为一种[^。！？；\n]{0,16}", "作为一种……"),
    (r"具有[^。！？；\n]{0,16}的特点", "具有……的特点"),
    (r"关于[^。！？；\n]{0,16}的", "关于……的"),
    (r"就[^。！？；\n]{0,16}而言", "就……而言"),
    (r"在[^。！？；\n]{0,16}过程中", "在……过程中"),
    (r"对[^。！？；\n]{0,16}进行", "对……进行"),
    (r"被[^。！？；\n]{0,16}所", "被……所……"),
    (r"为[^。！？；\n]{0,16}所", "为……所……"),
    (r"起到了[^。！？；\n]{0,16}的作用", "起到了……的作用"),
]

# 句式 / 修辞模式。severity: strong / medium / weak
SYNTAX_PATTERNS = [
    {
        "id": "negation_contrast",
        "name": "否定式对比",
        "layer": "L2",
        "severity": "strong",
        "regex": r"(?:不是|并非|不在于)[^。！？；\n]{1,48}?(?:而是|而在于)",
        "advice": "直接陈述事实和判断；A 与 B 不冲突时不要硬写转折。",
    },
    {
        "id": "not_only_also",
        "name": "递进式排比",
        "layer": "L2",
        "severity": "medium",
        "regex": r"(?:不仅|不但)[^。！？；\n]{1,48}?(?:更是|更在于|而且)",
        "advice": "“不仅……更是……”容易制造伪洞察；直接说后一项为什么重要。",
    },
    {
        "id": "colon_definition",
        "name": "冒号定义句",
        "layer": "L2",
        "severity": "medium",
        "regex": r"(?:关键在于|核心在于|本质在于|问题在于|答案在于|真正的|核心是|关键是|重点是)\s*[：:]",
        "advice": "把定义融进正常句子，避免“标签+冒号+解释”的套路。",
    },
    {
        "id": "pseudo_depth",
        "name": "句尾伪深度",
        "layer": "L2",
        "severity": "medium",
        "regex": r"[，,]\s*(?:凸显|彰显|体现|反映|意味着|确保了|印证|折射|标志着)[^。！？；\n]{0,30}",
        "advice": "事实本身能说明问题时，删掉贴意义的尾巴。",
    },
    {
        "id": "em_dash",
        "name": "破折号插入",
        "layer": "L2",
        "severity": "weak",
        "regex": r"——[^。！？；\n]{1,40}——?",
        "advice": "破折号只留给真正需要的插入或转折，技术文档优先用逗号或正常句子。",
    },
    {
        "id": "de_chain",
        "name": "的字链 / 紧密偏正嵌套",
        "layer": "L2",
        "severity": "weak",
        "regex": r"(?:[^。！？；，、\n]{1,5}的){3,}[^。！？；，、\n]{0,8}",
        "advice": "把长定语拆成短句，一个句子只承载一到两个信息点。",
    },
    {
        "id": "nominalization",
        "name": "名词化",
        "layer": "L2",
        "severity": "medium",
        "regex": r"(?:进行|开展|实施|作出|给予)[^。！？；\n]{0,14}?的(?:工作|过程|行为|活动|方式|结果|目标|要求|任务|管理|建设|优化|提升)",
        "advice": "让动词回到谓语位置，明确动作主体。",
    },
    {
        "id": "passive_stack",
        "name": "被字句堆叠",
        "layer": "L2",
        "severity": "weak",
        "regex": r"被[^。！？；\n]{0,24}被[^。！？；\n]{0,24}",
        "advice": "能确定施事者的第一处改为主动，保留必要的被动以维持归因。",
    },
    {
        "id": "slogan",
        "name": "宣传语 / 极致化表达",
        "layer": "L2",
        "severity": "strong",
        "regex": r"(?:极致|标杆|梦想之选|行业领先|世界一流|国内领先|遥遥领先|颠覆|革命性|前所未有|完美|零缺陷|百分之百)",
        "advice": "删掉不提供信息的赞美，保留原文实际给出的特征。",
    },
    {
        "id": "invalid_dialectic",
        "name": "无效辩证",
        "layer": "L4",
        "severity": "strong",
        "regex": r"(?:既要[^。！？；\n]{1,48}也要|一方面[^。！？；\n]{1,64}另一方面|有利有弊|双刃剑|机遇与挑战并存|辩证(?:看待|地看|看待问题)?)",
        "advice": "明确在什么条件下选什么、放弃什么、代价由谁承担。",
    },
    {
        "id": "correct_nonsense",
        "name": "正确废话",
        "layer": "L4",
        "severity": "medium",
        "regex": r"(?:需要|要|应)(?:结合|根据|围绕|立足)[^。！？；\n]{0,24}(?:实际|情况|需求|特点)[^。！？；\n]{0,24}(?:综合|统筹|系统|全面)[^。！？；\n]{0,24}(?:考虑|谋划|推进|实施)",
        "advice": "把空话转成有条件、有选择、有成本的具体判断。",
    },
    {
        "id": "over_elevation",
        "name": "过度拔高",
        "layer": "L4",
        "severity": "strong",
        "regex": r"(?:里程碑|标志性|历史性|划时代|新篇章|新台阶|新格局|新征程|重要转折|高光时刻|具有[^。！？；\n]{0,12}意义)",
        "advice": "去掉意义附着，只陈述实际发生的变化。",
    },
    {
        "id": "vague_gain",
        "name": "万能增益句",
        "layer": "L4",
        "severity": "medium",
        "regex": r"(?:有效|显著|全面|持续|不断)?(?:提升|提高|增强|改善|优化)[^。！？；\n]{0,12}(?:能力|水平|效率|质量|效果|体验)",
        "advice": "把“提升能力”落到具体对象、动作、数值和结果。",
    },
    {
        "id": "empty_support",
        "name": "空泛支撑句",
        "layer": "L4",
        "severity": "medium",
        "regex": r"(?:提供有力支撑|奠定坚实基础|注入新动能|提供新机遇|具有重要作用|发挥重要作用|起到关键作用)",
        "advice": "说明具体支撑了什么、如何支撑、代价是什么。",
    },
    {
        "id": "over_smooth",
        "name": "因果过度顺滑",
        "layer": "L4",
        "severity": "weak",
        "regex": r"(?:迅速|顺利|一次|成功|彻底|全面)[^。！？；\n]{0,10}(?:解决|实现|完成|提升|改善|落地)",
        "advice": "还原真实的尝试顺序、错误假设和修正过程；阻力要克制。",
    },
    {
        "id": "essence_claim",
        "name": "本质化断言",
        "layer": "L4",
        "severity": "medium",
        "regex": r"(?:本质上|本质是|根本在于|说到底|归根结底)[^。！？；\n]{0,30}",
        "advice": "把“本质”拆成可观察的机制、条件和证据；不要用本质化断言替代论证。",
    },
    {
        "id": "emphasis_meta",
        "name": "强调式元叙述",
        "layer": "L2",
        "severity": "medium",
        "regex": r"(?:需要强调的是|值得强调的是|更重要的是|特别需要指出|必须强调的是)[^。！？；\n]{0,30}",
        "advice": "删掉“需要强调”的自我提示，直接说被强调的内容。",
    },
    {
        "id": "enumerative_ism",
        "name": "一是/二是式机械列举",
        "layer": "L2",
        "severity": "medium",
        "regex": r"(?:一是[^。！？；\n]{0,40}[，,；;]\s*二是|二是[^。！？；\n]{0,40}[，,；;]\s*三是|一方面[^。！？；\n]{0,40}[，,；;]\s*另一方面)",
        "advice": "并列项超过两项时，先判断是否真的需要列举；需要时用内容分组，不要用编号凑结构。",
    },
    {
        "id": "true_definition",
        "name": "“真正的……是”定义句",
        "layer": "L2",
        "severity": "medium",
        "regex": r"真正的[^。！？；\n]{0,16}(?:是|在于)",
        "advice": "直接说判断，不要用“真正的 X 是 Y”制造洞察感。",
    },
    {
        "id": "section_meta",
        "name": "节前预告式元叙述",
        "layer": "L2",
        "severity": "medium",
        "regex": r"(?:本节|本章|本文)(?:将|主要|旨在|试图|重点|下面|接下来|拟)[^。！？；\n]{0,30}",
        "advice": "删掉“本节将……”的预告，直接进入内容；确有导航需要时用标题承担。",
    },
    {
        "id": "with_development",
        "name": "“随着……发展”铺垫",
        "layer": "L3",
        "severity": "weak",
        "regex": r"随着[^。！？；\n]{0,30}(?:发展|演进|普及|深入|兴起|成熟)",
        "advice": "直接陈述当前事实、问题或结论，不铺时代背景。",
    },
    {
        "id": "generic_significance",
        "name": "泛化意义附着",
        "layer": "L2",
        "severity": "medium",
        "regex": r"(?:标志着|彰显了|凸显了|反映了|意味着|印证了|折射出)[^。！？；\n]{0,30}",
        "advice": "事实本身能说明问题时，删掉“标志着/彰显了”这类意义尾巴。",
    },
]

# 文档级模板模式
TEMPLATE_OPENING = [
    r"^随着[^。！？\n]{0,40}(?:发展|深入|演进|普及|兴起)",
    r"^在[^。！？\n]{0,30}背景下",
    r"^近年来",
    r"^当前[，,]", r"^目前[，,]",
    r"^在[^。！？\n]{0,20}浪潮下",
    r"^面对[^。！？\n]{0,30}的新形势",
    r"^为了[^。！？\n]{0,30}(?:推动|促进|加快|落实)",
    r"^众所周知",
]

TEMPLATE_CLOSING = [
    r"综上所述", r"总而言之", r"未来可期", r"具有重要意义",
    r"必将[^。！？\n]{0,30}", r"让我们[^。！？\n]{0,30}",
    r"为[^。！？\n]{0,20}贡献力量", r"谱写[^。！？\n]{0,20}新篇章",
]

PLACEHOLDER_PATTERNS = [
    r"\[[^\]]*(?:编写思路|本章定位|可参考内容要点|待补|待定|TODO|TBD)[^\]]*\]",
    r"【[^】]*(?:编写思路|本章定位|待补|待定|TODO|TBD)[^】]*】",
    r"(?:待补充|待完善|需补充|此处省略|（略）|\(略\)|此处略|以下略)",
]

NOTE_MARKERS = [
    "[编写思路", "[本章定位", "[可参考内容要点", "【编写思路", "【本章定位",
    "【可参考内容要点", "编写思路：", "本章定位：", "可参考内容要点：",
]

# 具体度 / 证据 / 判断 / 边界 / 风险 / 经验
NUMBER_RE = re.compile(
    r"\d+(?:\.\d+)?\s*(?:%|‰|万|亿|千|百|个|次|人|天|年|月|日|小时|分钟|秒|毫秒|"
    r"MB|GB|TB|PB|QPS|TPS|ms|s|核|路|层|级|项|类|种|倍|成|分|元|万元|亿元)?"
)
DATE_RE = re.compile(r"(?:\d{4}年(?:\d{1,2}月)?(?:\d{1,2}日)?|\d{4}[-/]\d{1,2}(?:[-/]\d{1,2})?|\d{1,2}月\d{1,2}日)")
PERCENT_RE = re.compile(r"\d+(?:\.\d+)?\s*%")
RANGE_RE = re.compile(r"\d+(?:\.\d+)?\s*[~～\-–—至到]\s*\d+(?:\.\d+)?")
EN_TERM_RE = re.compile(r"[A-Za-z][A-Za-z0-9+.#/_\-]{1,}")
CITATION_RE = re.compile(r"(?:\[\d+\]|\[\d+[-,]\d+\]|（[A-Za-z][^）]{0,40}\d{4}[^）]*）|\([A-Za-z][^)]{0,40}\d{4}[^)]*\)|https?://\S+|第\s*\d+\s*章|参考文献|来源[：:])")
PROPER_NOUN_RE = re.compile(r"[\u4e00-\u9fffA-Za-z0-9]{2,20}(?:公司|集团|中心|实验室|大学|研究院|研究所|委员会|基金会|协会|联盟|银行|医院|政府|部|厅|局)")
FILE_PATH_RE = re.compile(r"(?:[\w.-]+/){2,}[\w.-]+\.(?:ts|tsx|js|jsx|py|go|rs|java|c|cc|cpp|h|hpp|md|json|yaml|yml|toml|sh|sql)")
CODE_REF_RE = re.compile(r"`[^`\n]{2,60}`|(?<![0-9a-f])[0-9a-f]{7,40}(?![0-9a-f])")
TECH_TERM_RE = re.compile(
    r"(?:操作系统|内核|调度|进程|线程|中断|内存|缓存|接口|协议|编译|部署|容器|集群|网关|"
    r"数据库|事务|索引|并发|锁|队列|智能体|模型|算力|推理|上下文|记忆|权限|审计|沙箱|"
    r"虚拟化|微服务|分布式|架构|组件|模块|服务|数据流|状态机|编译器|虚拟机|文件系统|"
    r"网络|存储|安全|加密|认证|授权|可观测|可追溯|容灾|备份|负载均衡|消息队列)"
)
DECISION_RE = re.compile(r"(?:建议|推荐|选择|采用|放弃|优先|取舍|权衡|替代|不采用|冻结|保留|删除|迁移|拆分|合并|决策|结论|路线)")
BOUNDARY_RE = re.compile(r"(?:前提|条件|边界|限制|局限|不适用|除外|仅当|只有[^。！？；\n]{0,20}才|取决于|视[^。！？；\n]{0,12}而定|在[^。！？；\n]{0,16}情况下|不超过|至少|最多|不少于|不高于|不低于|范围内|适用范围)")
RISK_RE = re.compile(r"(?:风险|隐患|挑战|代价|成本|副作用|失败|故障|降级|回退|回滚|禁止|不得|慎用|脆弱|攻击面|漏洞|依赖|锁定)")
EXPERIENCE_RE = re.compile(r"(?:试点|实测|测试|运行|部署|上线|复现|验证|排查|发现|最初|后来|此前|上次|经验|教训|踩坑|回滚|现场|一线|项目中|实践中)")
FIRST_PERSON_RE = re.compile(r"(?:我们|我方|笔者|本人|团队|项目组)")
CLAIM_RE = re.compile(r"(?:表明|说明|证明|意味着|可见|因此|所以|结论|说明|显示|指出)")
BALANCE_RE = re.compile(r"(?:既要|一方面|另一方面|既[^。！？；\n]{0,16}又|不仅[^。！？；\n]{0,16}而且|同时[^。！？；\n]{0,8}也|有利有弊|双刃剑|辩证)")

# 体裁画像：用于必需件检查，不用于判断“是不是 AI”。
GENRE_KEYWORDS = {
    "whitepaper": ["白皮书", "技术白皮书", "产业白皮书", "系统架构篇"],
    "architecture": ["架构设计", "软件架构", "系统架构", "设计说明书", "架构说明"],
    "proposal": ["技术方案", "方案设计", "项目方案", "实施方案", "建设方案"],
    "report": ["汇报", "工作报告", "进展报告", "呈报", "汇报材料"],
    "weekly": ["周报", "月报", "工作周报", "工作月报"],
    "minutes": ["会议纪要", "纪要", "会议记录"],
    "email": ["邮件", "致", "尊敬的", "您好"],
    "summary": ["技术总结", "项目总结", "复盘", "总结报告"],
    "academic": ["摘要", "论文", "研究报告", "文献综述", "研究方法"],
    "prd": ["产品需求", "需求文档", "PRD", "需求规格"],
    "standard": ["标准", "规范", "指南", "白皮书标准", "技术要求"],
    "discussion": ["讨论记录", "讨论", "访谈", "调研记录", "研究笔记", "对话记录"],
    "brainstorm": ["头脑风暴", "发散", "创意", "备选方向", "前瞻技术方向"],
    "analysis": ["能力分析", "技术分析", "研判", "评估报告", "洞察"],
}

REQUIRED_ELEMENTS = {
    "whitepaper": {
        "问题/背景": ["问题", "背景", "趋势", "挑战", "现状"],
        "架构/机制": ["架构", "机制", "原理", "模型", "框架"],
        "能力/价值": ["能力", "价值", "优势", "作用", "收益"],
        "实践/验证": ["实践", "验证", "案例", "试点", "测试", "数据"],
        "结论": ["结论", "总结", "判断", "建议", "展望"],
    },
    "architecture": {
        "目标": ["目标", "需求", "约束"],
        "组件": ["组件", "模块", "服务", "子系统"],
        "接口/数据流": ["接口", "数据流", "协议", "调用"],
        "关键机制": ["机制", "流程", "调度", "容错", "缓存"],
        "容量/容灾": ["容量", "性能", "容灾", "可用性", "扩展"],
    },
    "proposal": {
        "问题/背景": ["问题", "背景", "现状", "痛点"],
        "方案对比": ["方案", "对比", "备选", "替代"],
        "推荐方案": ["推荐", "建议", "选择", "结论"],
        "风险/应对": ["风险", "应对", "限制", "代价"],
        "实施计划": ["计划", "阶段", "里程碑", "排期", "进度"],
    },
    "report": {
        "核心结论": ["结论", "判断", "建议", "决策"],
        "关键数据": ["数据", "指标", "结果", "完成"],
        "进展/问题": ["进展", "问题", "风险", "阻塞"],
        "决策请求": ["决策", "请求", "批准", "选择"],
        "下一步": ["下一步", "计划", "后续", "安排", "路线", "投入", "行动"],
    },
    "weekly": {
        "本期完成": ["完成", "已上线", "已交付", "结果"],
        "进行中": ["进行中", "推进", "进展", "开发中"],
        "风险/求助": ["风险", "阻塞", "求助", "需要"],
        "下期计划": ["下周", "下期", "计划", "安排"],
    },
    "minutes": {
        "会议信息": ["时间", "地点", "参会", "主持"],
        "讨论要点": ["讨论", "议题", "意见", "分歧"],
        "决议": ["决议", "决定", "结论", "同意"],
        "待办": ["待办", "行动项", "负责人", "截止"],
    },
    "email": {
        "称呼": ["您好", "各位", "尊敬的", "同事"],
        "来意": ["关于", "就", "来意", "联系", "申请"],
        "行动请求": ["请", "请求", "需要", "确认", "回复"],
        "截止/署名": ["截止", "之前", "谢谢", "此致", "署名"],
    },
    "summary": {
        "目标/结果": ["目标", "结果", "完成", "对比"],
        "关键过程": ["过程", "阶段", "实施", "过程"],
        "数据": ["数据", "指标", "提升", "下降"],
        "问题/原因": ["问题", "原因", "不足", "失败"],
        "经验/教训": ["经验", "教训", "复盘", "改进"],
    },
    "academic": {
        "摘要": ["摘要", "Abstract"],
        "方法": ["方法", "实验", "数据", "模型"],
        "结果": ["结果", "发现", "分析"],
        "讨论": ["讨论", "局限", "结论"],
        "参考文献": ["参考文献", "References", "引用"],
    },
    "prd": {
        "背景/用户": ["背景", "用户", "场景", "问题"],
        "需求": ["需求", "功能", "用例", "流程"],
        "方案": ["方案", "设计", "交互", "接口"],
        "指标": ["指标", "验收", "成功", "数据"],
        "风险": ["风险", "依赖", "限制", "异常"],
    },
    "standard": {
        "范围": ["范围", "适用", "Scope"],
        "术语": ["术语", "定义", "缩略语"],
        "要求": ["要求", "必须", "应", "不得"],
        "例外": ["例外", "除非", "除", "不适用"],
        "一致性": ["一致性", "符合", "验证", "测试"],
    },
    "discussion": {
        "背景/问题": ["背景", "问题", "假设", "起因"],
        "观点/判断": ["认为", "判断", "结论", "共识", "发现"],
        "证据/来源": ["源码", "代码", "文档", "访谈", "数据", "证据", "路径"],
        "分歧/局限": ["分歧", "局限", "不足", "未确认", "待验证"],
        "结论/待办": ["结论", "待办", "下一步", "建议", "需要"],
    },
    "brainstorm": {
        "前提/坐标": ["前提", "坐标", "约束", "优势", "劣势"],
        "方向/方案": ["方向", "方案", "路径", "机会"],
        "判断/优先级": ["判断", "优先", "价值", "高", "中", "低"],
        "风险/边界": ["风险", "边界", "不能", "代价", "约束"],
        "下一步": ["下一步", "验证", "试点", "投入", "工程起点"],
    },
    "analysis": {
        "问题": ["问题", "现状", "挑战"],
        "证据": ["数据", "证据", "案例", "测试", "来源"],
        "判断": ["判断", "结论", "建议", "边界"],
        "建议": ["建议", "投入", "路线", "优先"],
    },
}

# 软性词后面出现这些内容，说明已经落到具体对象/动作，降级处理。
CONCRETE_AFTER_RE = re.compile(
    r"(?:\d|[A-Za-z]{2,}|[\u4e00-\u9fff]{2,}(?:接口|模块|组件|服务|系统|平台|流程|策略|算法|协议|目录|网关|实例|节点|任务|工单|指标|数据|日志|配置|版本|团队|用户|客户|场景|行业|设备|终端|芯片|模型|智能体|应用|权限|规则|标准|规范|文档|代码|测试|部署|上线))"
)
# 后接独立具体名词（不需要前缀），用于“统筹模型与算力”“优化接口”这类真实动作。
CONCRETE_TERM_RE = re.compile(
    r"^(?:模型|算力|接口|模块|组件|服务|系统|平台|流程|策略|算法|协议|目录|网关|实例|节点|任务|工单|指标|数据|日志|配置|版本|团队|用户|客户|场景|行业|设备|终端|芯片|智能体|应用|权限|规则|标准|规范|文档|代码|测试|部署|上线|连接池|线程池|缓存|队列|索引|事务|网关|注册中心|配置中心|审计日志|快照|配额|预算|计量|路由|编排|调度|隔离|回滚|灰度|压测|工单|基线|看板|告警)"
)

# 软性词的出现语境规则：命中这些搭配时视为真实术语/具体动作，降级。
SOFT_CONTEXT_RULES = {
    "系统": r"(?:操作|文件|业务|应用|平台|分布|嵌入|管理信息|软件|硬件|网络|存储|安全|权限|调度|任务|资源|数据|智能体|模型|推理|运行|服务|交易|支付|风控|生产|研发|供应链)系统",
    "框架": r"(?:模型与|技术|应用|开发|智能体|开源|参考|系统|治理|安全|测试)框架",
    "模式": r"(?:商业|运行|部署|服务|技术|开发|设计|架构|协作|治理|工作|思维|业务|交付|运营)模式|模式(?:明确|清晰|固定|成熟)",
    "驱动": r"(?:新|软件|硬件|设备|内核|外设|网卡)?驱动(?:程序|开发|接口|API|迁移|模块|层)?",
    "对齐": r"(?:按|与|和|同)[^。！？；\n]{0,10}对齐|对齐(?:政策|标准|规范|目标|依赖树|接口|协议|版本|口径)",
    "构建": r"构建(?:一层|一套|一个|一组|一条|面向|基于)",
    "形成": r"形成(?:一层|一套|一个|一组|一条|面向|基于)",
    "能力": r"(?:安全|技术|系统|平台|核心|业务|产品|服务|研发|交付|运维|治理|工程|组织)能力",
    "机制": r"(?:调度|缓存|安全|实现|运行|协作|治理|激励|反馈|同步|异步|容错|重试|准入|退出|横切|内核级|服务层|内核层|外部|签名|实例侧|上述|默认|隔离|配额|审计|执行|协议|技术|工程|权限|协同|通信|部署|运维|交付|信任|授权|计费|计量|路由|编排|发现|注册)机制|机制(?:细节|实现|主张|参照|设计|演进|成熟度|保障|能力|供给|支撑|衔接|归集|组成|集合|层|域|侧|内|上)",
    "路径": r"(?:技术|演进|实现|迁移|调用|升级|发展|执行|学习|转化|落地|建设|适配|研究|改造|复用|交付|部署|决策)路径|路径(?:依赖|设计|选择|规划|提取)",
    "维度": r"(?:时间|空间|成本|性能|安全|业务|技术|数据|治理|价值)维度",
    "链路": r"(?:调用|数据|业务|服务|交易|供应链|工具|任务|执行|安全|治理|消息|协作|运行|全|通信|状态|交付|审计)链路",
    "体系": r"(?:技术|标准|安全|治理|管理|研发|质量|服务|培训|认证|协议|权限|横切|指标|规范|开源|产业|应用|能力|信任|身份|授权|审计|可观测)体系|体系(?:化|设计|建设|架构|能力|治理|演进|衔接|归属)",
    "格局": r"(?:产业|竞争|市场|技术|全球|区域)格局",
    "效能": r"(?:系统|组织|研发|工程|运营|资源)效能",
    "竞争力": r"(?:核心|产品|技术|产业|企业|国际)竞争力",
    "要素": r"(?:生产|技术|数据|人才|资本|关键)要素",
    "生态": r"(?:开源|技术|产业|应用|商业|开发者|伙伴|供应链|公开|系统|图形处理器|国产|跨|跨OS)生态|生态(?:互操作|社区|贯通|流通|互联|建设|繁荣|体系|开放|治理|安全|发展|融合|协同|伙伴|合作|适配|扩展|现状|方向)",
    "能力": r"(?:安全|技术|系统|平台|核心|业务|产品|服务|研发|交付|运维|治理|工程|组织|复用)能力|能力(?:复用|开放|模型|清单|矩阵|供给|分类|封装|注册|发现|调用)",
    "实现": r"(?:重复|独立|分别|自行|已经|尚未|一次)实现|实现(?:功能|接口|协议|目标|模块|组件|服务)",
    "统筹": r"统筹(?:模型|算力|资源|数据|安全|成本|业务|技术)",
}


# ---------------------------------------------------------------------------
# 基础统计
# ---------------------------------------------------------------------------

def content_len(s: str) -> int:
    return len(re.findall(r"[\u4e00-\u9fffA-Za-z0-9]", s))


def split_sentences(text: str) -> list[str]:
    text = re.sub(r"[ \t\u00a0\u3000]+", "", text)
    parts = re.findall(r"[^。！？；!?;\n]+[。！？；!?;]?", text)
    out = []
    for p in parts:
        p = p.strip()
        if content_len(p) >= 2:
            out.append(p)
    return out


def split_clauses(text: str) -> list[str]:
    parts = re.split(r"[。！？；，、,.!?;：:]", text)
    return [re.sub(r"\s+", "", p) for p in parts if content_len(p) >= 2]


def cv(values: list[float]) -> float:
    if len(values) < 2:
        return 0.0
    m = statistics.mean(values)
    if m == 0:
        return 0.0
    return statistics.pstdev(values) / m


def percentile(values: list[float], p: float) -> float:
    if not values:
        return 0.0
    s = sorted(values)
    k = max(0, min(len(s) - 1, int(round((len(s) - 1) * p))))
    return s[k]


def entropy(values: Iterable[str]) -> float:
    vals = list(values)
    if not vals:
        return 0.0
    c = Counter(vals)
    total = len(vals)
    return -sum((n / total) * math.log2(n / total) for n in c.values())


def jaccard_bigrams(a: str, b: str) -> float:
    ba = {a[i:i + 2] for i in range(len(a) - 1)}
    bb = {b[i:i + 2] for i in range(len(b) - 1)}
    if not ba or not bb:
        return 0.0
    return len(ba & bb) / len(ba | bb)


def per_1000(n: int, chars: int) -> float:
    return round(n / chars * 1000, 2) if chars else 0.0


def saturate(raw: float, k: float) -> float:
    """把无界密度映射到 0-100，避免长文/短文尺度差异。"""
    if raw <= 0:
        return 0.0
    return round(100 * (1 - math.exp(-raw / k)), 1)


# ---------------------------------------------------------------------------
# 文档解析
# ---------------------------------------------------------------------------

def parse_document(path: Path, paragraph_mode: str = "auto") -> tuple[str, list[dict]]:
    if extract_document is not None and path.suffix.lower() in {".docx", ".md", ".markdown", ".txt", ".text", ".html", ".htm"}:
        text, blocks = extract_document(path)
        # extract_text 已经按块插入空行；这里仍允许强制行模式。
        if paragraph_mode == "line":
            blocks = [b for b in blocks if b.get("type") != "paragraph"] + [
                {"type": "paragraph", "text": t.strip()}
                for t in text.splitlines() if t.strip() and not t.strip().startswith("#")
            ]
        return text, blocks

    raw = path.read_text(encoding="utf-8-sig", errors="ignore")
    blocks: list[dict] = []
    if paragraph_mode == "line":
        chunks = [c.strip() for c in raw.splitlines() if c.strip()]
    else:
        chunks = [c.strip() for c in re.split(r"\n\s*\n", raw) if c.strip()]
        if len(chunks) <= 1:
            chunks = [c.strip() for c in raw.splitlines() if c.strip()]
    for c in chunks:
        if re.match(r"^#{1,6}\s+", c):
            m = re.match(r"^(#{1,6})\s+(.*)$", c)
            blocks.append({"type": "heading", "level": len(m.group(1)), "text": m.group(2).strip()})
        elif re.match(r"^\s*(?:[-*+]|\d+[.)])\s+", c):
            blocks.append({"type": "list_item", "text": re.sub(r"^\s*(?:[-*+]|\d+[.)])\s+", "", c).strip()})
        elif re.match(r"^\s*\|.*\|\s*$", c):
            blocks.append({"type": "table_row", "text": c.strip()})
        else:
            blocks.append({"type": "paragraph", "text": c})
    return raw, blocks


def block_text(b: dict) -> str:
    if b["type"] == "table":
        return "\n".join(" | ".join(row) for row in b.get("rows", []))
    return b.get("text", "")


def is_note_block(b: dict) -> bool:
    t = block_text(b)
    if any(marker in t for marker in NOTE_MARKERS):
        return True
    if re.fullmatch(r"[\[【].{0,80}[\]】]", t.strip()):
        return True
    if re.search(r"(?:TODO|TBD|待补充|待确认|此处省略)", t):
        return True
    return False


def classify_blocks(blocks: list[dict]) -> dict:
    prose, headings, list_items, tables, quotes, codes, notes = [], [], [], [], [], [], []
    for b in blocks:
        t = block_text(b).strip()
        if not t:
            continue
        if b["type"] == "heading":
            headings.append(b)
        elif b["type"] == "table" or b["type"] == "table_row":
            tables.append(b)
        elif b["type"] == "list_item":
            if is_note_block(b):
                notes.append(b)
            else:
                list_items.append(b)
        elif b["type"] == "code":
            codes.append(b)
        elif b["type"] == "quote":
            quotes.append(b)
        else:
            if is_note_block(b):
                notes.append(b)
            else:
                prose.append(b)
    return {
        "prose": prose, "headings": headings, "list_items": list_items,
        "tables": tables, "quotes": quotes, "codes": codes, "notes": notes,
    }


# ---------------------------------------------------------------------------
# 模式命中
# ---------------------------------------------------------------------------

def _inside_quotes(text: str, pos: int) -> bool:
    before = text[:pos]
    return before.count("“") > before.count("”") or before.count("《") > before.count("》")


def _classify_soft(word: str, text: str, start: int, end: int, btype: str) -> tuple[str, str]:
    """返回 (severity, reason)。severity: low / medium / high。"""
    if btype in {"heading", "table", "table_row"}:
        return "low", "标题/表格中的术语，需人工确认"
    if _inside_quotes(text, start):
        return "low", "引号内，可能是引用或专名"
    before = text[max(0, start - 14):start]
    after = text[end:end + 18]
    window = before + word + after
    for comp in TECH_COMPOUNDS:
        if word in comp and comp in window:
            return "low", f"技术搭配（{comp}）"
    rx = SOFT_CONTEXT_RULES.get(word)
    if rx and re.search(rx, window):
        m = re.search(rx, window)
        return "low", f"术语/具体搭配（{m.group(0) if m else word}）"
    if CONCRETE_AFTER_RE.search(after) or CONCRETE_TERM_RE.search(after):
        return "low", "后接具体对象/数字，已落地"
    if re.search(r"(?:提升|优化|降低|减少|增加|缩短|扩展到|覆盖|支撑|承载)\s*$", before) and CONCRETE_AFTER_RE.search(after):
        return "low", "动词后接具体对象"
    return "medium", "抽象词，未落到具体对象/结果"


def _context(text: str, start: int, end: int, width: int = 28) -> str:
    left = text[max(0, start - width):start].replace("\n", " ")
    right = text[end:end + width].replace("\n", " ")
    return f"{left}【{text[start:end]}】{right}"


def find_literal_hits(words: list[str], text: str, btype_map: list[tuple[int, int, str]], category: str, layer: str, severity: str, advice: str) -> list[dict]:
    hits: list[dict] = []
    for w in words:
        start = 0
        while True:
            idx = text.find(w, start)
            if idx < 0:
                break
            end = idx + len(w)
            btype = _btype_at(btype_map, idx)
            sev = severity
            reason = ""
            if category == "soft":
                sev, reason = _classify_soft(w, text, idx, end, btype)
            elif _inside_quotes(text, idx):
                sev = "low"
                reason = "引号内，可能是引用"
            hits.append({
                "pattern": w,
                "name": w,
                "category": category,
                "layer": layer,
                "severity": sev,
                "reason": reason,
                "context": _context(text, idx, end),
                "start": idx,
                "end": end,
                "block_type": btype,
            })
            start = end
            if len(hits) >= 200:
                break
    return hits


def _btype_at(btype_map: list[tuple[int, int, str]], pos: int) -> str:
    for start, end, t in btype_map:
        if start <= pos < end:
            return t
    return "paragraph"


def find_regex_hits(pattern: dict, text: str, btype_map: list[tuple[int, int, str]]) -> list[dict]:
    hits = []
    for m in re.finditer(pattern["regex"], text, re.M):
        start, end = m.start(), m.end()
        if start == end:
            continue
        btype = _btype_at(btype_map, start)
        sev = pattern["severity"]
        reason = ""
        if btype in {"heading", "table", "table_row"} and sev == "weak":
            sev = "low"
            reason = "标题/表格中的结构，需人工确认"
        if _inside_quotes(text, start) and sev != "strong":
            sev = "low"
            reason = "引号内，可能是引用"
        hits.append({
            "pattern": pattern["id"],
            "name": pattern["name"],
            "category": pattern["layer"],
            "layer": pattern["layer"],
            "severity": sev,
            "reason": reason,
            "context": _context(text, start, end),
            "start": start,
            "end": end,
            "block_type": btype,
            "advice": pattern["advice"],
        })
        if len(hits) >= 200:
            break
    return hits


def find_parallel_hits(text: str, spans: list[tuple[int, int, str]]) -> list[dict]:
    """识别空泛的三段式/四字排比。

    v1 用“三个顿号项”做正则，会把“隐藏测试、静态分析、真机验证”这类真实
    并列误报。这里要求至少两个项属于空泛词集合，或四项中至少三项属于，
    并且跳过列表项和表格。
    """
    hits: list[dict] = []
    for m in re.finditer(r"[\u4e00-\u9fff]{2,8}(?:[、，][\u4e00-\u9fff]{2,8}){2,3}", text):
        btype = _btype_at(spans, m.start())
        if btype in {"list_item", "table", "table_row", "heading"}:
            continue
        items = [x.strip() for x in re.split(r"[、，]", m.group(0)) if x.strip()]
        if not 3 <= len(items) <= 4:
            continue
        empty = sum(1 for x in items if x in EMPTY_PARALLEL_WORDS)
        if empty >= 2 or (len(items) == 4 and empty >= 3):
            hits.append({
                "pattern": "empty_parallel",
                "name": "空泛三段式/四字排比",
                "category": "L2",
                "layer": "L2",
                "severity": "medium",
                "reason": "并列项为空泛形容词/抽象词，未承载具体差异",
                "context": _context(text, m.start(), m.end()),
                "start": m.start(),
                "end": m.end(),
                "block_type": btype,
                "advice": "把三项拆成有具体内容、可验证的差异；全是形容词就删除。",
            })
    return hits


def postprocess_hits(hits: list[dict], text: str) -> list[dict]:
    """按上下文降低误报：真实并列、有优先级的辩证、标题中的价值主张等。"""
    out = []
    for h in hits:
        name = h["name"]
        ctx = h["context"]
        btype = h.get("block_type", "paragraph")
        sev = h["severity"]
        reason = h.get("reason", "")

        if h["pattern"] == "not_only_also":
            # “不仅包括……还包括……”是正常枚举，不是伪洞察。
            m = re.search(r"不仅(?:包括|覆盖|涉及|支持|有|是)[^。！？；\n]{0,40}", ctx)
            if m:
                sev, reason = "low", "正常枚举（不仅包括/覆盖/涉及），非伪递进"

        if h["pattern"] == "invalid_dialectic":
            sentence = _sentence_around(text, h["start"], h["end"])
            if re.search(r"(?:优先|建议|取决于|条件|代价|取舍|但|然而|因此|所以|在[^。！？；\n]{0,12}情况下)", sentence):
                sev, reason = "medium", "有优先级/条件/代价，属于有效权衡"
            elif re.search(r"有利有弊|双刃剑|机遇与挑战并存|辩证", ctx):
                sev, reason = "strong", "只做平衡表态，没有取舍和优先级"
            elif btype == "heading":
                sev, reason = "low", "标题中的价值陈述"
            else:
                sev = "medium"

        if h["pattern"] == "vague_gain":
            sentence = _sentence_around(text, h["start"], h["end"])
            if btype == "heading":
                sev, reason = "low", "标题中的价值主张，需正文支撑"
            elif re.search(r"\d", sentence) or CONCRETE_COMPONENT_RE.search(sentence):
                sev, reason = "low", "同句已有具体对象/数字"
            else:
                sev = "medium"

        if h["pattern"] == "colon_definition" and btype == "heading":
            sev, reason = "low", "标题中的定义，需正文展开"

        if h["pattern"] == "generic_significance":
            if re.search(r"(?:并不|不|不能|不等于)[^。！？；\n]{0,4}意味着", ctx):
                sev, reason = "low", "用于澄清/界定，不是意义附着"
            elif btype == "heading":
                sev, reason = "low", "标题中的判断，需正文支撑"

        if h["category"] == "meta" and re.search(r"(?:本节|本章|本文)[^。！？；\n]{0,4}(?:所称|所述|所指|指|定义)", ctx):
            sev, reason = "low", "术语定义处的正常指代"

        h = dict(h)
        h["severity"] = sev
        if reason:
            h["reason"] = reason
        out.append(h)
    return out


def _sentence_around(text: str, start: int, end: int) -> str:
    left = max(text.rfind("。", 0, start), text.rfind("！", 0, start), text.rfind("？", 0, start), text.rfind("\n", 0, start))
    right_candidates = [p for p in (text.find("。", end), text.find("！", end), text.find("？", end), text.find("\n", end)) if p >= 0]
    right = min(right_candidates) if right_candidates else len(text)
    return text[left + 1:right]


def build_scan_text(blocks: list[dict]) -> tuple[str, list[tuple[int, int, str]]]:
    """拼接可扫描文本，并记录每个字符区间对应的块类型。"""
    parts, spans = [], []
    pos = 0
    for b in blocks:
        t = block_text(b).strip()
        if not t:
            continue
        if b["type"] == "code":
            continue
        if parts:
            parts.append("\n")
            pos += 1
        parts.append(t)
        spans.append((pos, pos + len(t), b["type"]))
        pos += len(t)
    return "".join(parts), spans


ROADMAP_TITLE_RE = re.compile(r"(?:投入路线|实施路线|落地路径|路线图|roadmap|实施计划|推进计划|行动计划|时间表|重点举措|工作举措|保障措施|实施路径|行动方案|推进方案|重点任务|交付路径|交付计划)", re.I)
TIME_BUCKET_RE = re.compile(r"(?:\d+\s*[-–—~至]\s*\d+\s*(?:个月|年)|短期|中期|长期|立即启动|规模化|前沿)")
MAGIC_RATIO_RE = re.compile(r"\d+\s*%\s*[/／]\s*\d+\s*%\s*[/／]\s*\d+\s*%|\b\d{1,2}\s*/\s*\d{1,2}\s*/\s*\d{1,2}\b")
SYMMETRY_RE = re.compile(r"[一二三四五六七八九十两]\s*(?:条|个|套|项|类|批)")


def _iter_sections(text: str):
    matches = list(re.finditer(r"(?m)^(#{1,6})\s+(.+)$", text))
    for i, m in enumerate(matches):
        level = len(m.group(1))
        end = len(text)
        for n in matches[i + 1:]:
            if len(n.group(1)) <= level:
                end = n.start()
                break
        yield m.group(2).strip(), text[m.end():end], m.start(), end


def find_roadmap_template(text: str) -> list[dict]:
    """识别“日历 + 清单 + 比例”的顾问式路线图：没有负责人、依赖、基线、停止条件。"""
    hits = []
    for title, body, start, end in _iter_sections(text):
        if not ROADMAP_TITLE_RE.search(title):
            continue
        if len(body.strip()) < 80:
            continue
        time_buckets = TIME_BUCKET_RE.findall(body)
        ratio = MAGIC_RATIO_RE.findall(body)
        symmetry = SYMMETRY_RE.findall(body)
        if not time_buckets or not (ratio or symmetry):
            continue
        has_owner = bool(re.search(r"(?:负责人|责任人|owner|牵头|负责部门|主责|由.{0,12}负责)", body, re.I))
        has_dependency = bool(re.search(r"(?:前置|依赖|前提|入口条件|约束|先决)", body))
        has_criteria = bool(re.search(r"(?:通过标准|验收标准|完成标准|停止条件|回退条件|退出条件|kill|gate|门禁)", body, re.I))
        has_baseline = bool(re.search(r"(?:基线|当前值|现状|预算|人力|工时|容量)", body))
        missing = []
        if not has_owner:
            missing.append("负责人")
        if not has_dependency:
            missing.append("前置依赖")
        if not has_criteria:
            missing.append("通过/停止标准")
        if not has_baseline:
            missing.append("基线或资源口径")
        if len(missing) < 2:
            continue
        critical = [x for x in missing if x in {"负责人", "前置依赖", "通过/停止标准"}]
        severity = "strong" if len(critical) >= 2 else "medium"
        hits.append({
            "pattern": "roadmap_template",
            "name": "不可执行的计划/路线图",
            "category": "L4",
            "layer": "L4",
            "severity": severity,
            "reason": "路线图只有时间桶、清单和比例，缺少" + "、".join(missing),
            "context": body.strip().replace("\n", " ")[:200] + "…",
            "start": start,
            "end": end,
            "block_type": "section",
            "section": title.strip(),
            "advice": "路线图不是日历+清单+比例。补负责人、前置依赖、基线/资源口径、通过标准、停止条件；否则只是正确但不可执行的建议。",
        })
    return hits


def find_clusters(hits: list[dict], text: str, window: int = 300, min_categories: int = 3) -> list[dict]:
    """共现簇：300 字内同时出现 3 类以上有效信号，比单词命中更可信。"""
    effective = [h for h in hits if h["severity"] in {"strong", "medium"}]
    effective = sorted(effective, key=lambda h: h["start"])
    clusters = []
    for i, h in enumerate(effective):
        end = h["start"] + window
        group = [x for x in effective[i:] if x["start"] < end]
        layers = {x.get("layer", x.get("category", "")) for x in group}
        if len(layers) >= min_categories:
            start = min(x["start"] for x in group)
            stop = max(x["end"] for x in group)
            if clusters and start <= clusters[-1]["end"]:
                continue
            clusters.append({
                "start": start,
                "end": stop,
                "layers": sorted(layers),
                "hits": [x["name"] for x in group[:12]],
                "context": text[max(0, start - 20):min(len(text), stop + 20)],
            })
        if len(clusters) >= 10:
            break
    return clusters


# ---------------------------------------------------------------------------
# 主分析
# ---------------------------------------------------------------------------

def analyze(path: Path, genre: str = "auto", paragraph_mode: str = "auto") -> dict[str, Any]:
    raw_text, blocks = parse_document(path, paragraph_mode)
    cls = classify_blocks(blocks)
    prose_blocks = cls["prose"]
    list_blocks = cls["list_items"]
    heading_blocks = cls["headings"]
    note_blocks = cls["notes"]
    table_blocks = cls["tables"]

    prose_text = "\n".join(block_text(b) for b in prose_blocks)
    list_text = "\n".join(block_text(b) for b in list_blocks)
    heading_text = "\n".join(block_text(b) for b in heading_blocks)
    scan_text, spans = build_scan_text(blocks)
    full_text = raw_text

    chars = len(re.findall(r"[\u4e00-\u9fffA-Za-z0-9]", prose_text + list_text + heading_text))
    prose_chars = len(re.findall(r"[\u4e00-\u9fffA-Za-z0-9]", prose_text))
    note_chars = sum(len(re.findall(r"[\u4e00-\u9fffA-Za-z0-9]", block_text(b))) for b in note_blocks)

    # 句子 / 段落 / 列表统计
    sentences = split_sentences(prose_text)
    clauses = split_clauses(prose_text)
    sentence_lengths = [content_len(s) for s in sentences]
    para_lengths = [content_len(block_text(b)) for b in prose_blocks]
    list_lengths = [content_len(block_text(b)) for b in list_blocks]

    # 词表命中
    hits: list[dict] = []
    hits.extend(find_literal_hits(HARD_BANNED, scan_text, spans, "banned", "L1", "strong",
                                  "删除或改写为具体动作、对象和结果。"))
    hits.extend(find_literal_hits(SOFT_ABSTRACT, scan_text, spans, "soft", "L1", "medium",
                                  "检查是否落到具体对象、动作、数字或结果；技术术语保留。"))
    hits.extend(find_literal_hits(TRANSITION_WORDS, scan_text, spans, "transition", "L2", "medium",
                                  "删除程式化过渡，用事实顺序和逻辑关系衔接。"))
    hits.extend(find_literal_hits(VAGUE_ATTRIBUTION, scan_text, spans, "vague_attribution", "L1", "strong",
                                  "写明具体来源；没有来源就删除或标注“需补充出处”。"))
    hits.extend(find_literal_hits(BOOSTER_WORDS, scan_text, spans, "booster", "L2", "medium",
                                  "用事实、数据和边界替代绝对化断言。"))
    hits.extend(find_literal_hits(META_WORDS, scan_text, spans, "meta", "L2", "medium",
                                  "删除自证式元叙述，让内容本身说话。"))
    hits.extend(find_literal_hits(INFORMAL_WORDS, scan_text, spans, "informal", "L1", "medium",
                                  "改为平实、可直解的正式书面语；规范术语保留。"))
    for pat in SYNTAX_PATTERNS:
        hits.extend(find_regex_hits(pat, scan_text, spans))
    hits.extend(find_parallel_hits(scan_text, spans))
    for regex, label in TRANSLATIONESE_PATTERNS:
        for m in re.finditer(regex, scan_text):
            hits.append({
                "pattern": "translationese",
                "name": f"翻译腔：{label}",
                "category": "translationese",
                "layer": "L2",
                "severity": "medium",
                "reason": "",
                "context": _context(scan_text, m.start(), m.end()),
                "start": m.start(),
                "end": m.end(),
                "block_type": _btype_at(spans, m.start()),
                "advice": "还原成中文的正常主谓宾，少用“进行/对于/在……方面/使得/从而”。",
            })

    hits.extend(find_roadmap_template(full_text))

    # 上下文降级 / 误报抑制
    hits = postprocess_hits(hits, scan_text)

    # 去重：同一区间同一名称只保留最高严重度
    dedup: dict[tuple[int, int, str], dict] = {}
    rank = {"low": 0, "medium": 1, "strong": 2, "high": 3}
    for h in hits:
        key = (h["start"], h["end"], h["name"])
        if key not in dedup or rank.get(h["severity"], 0) > rank.get(dedup[key]["severity"], 0):
            dedup[key] = h
    hits = sorted(dedup.values(), key=lambda h: (h["start"], h["end"]))

    # 命中分层：effective 计入风险，suppressed 只作提示。
    suppressed = [h for h in hits if h["severity"] == "low"]
    effective = [h for h in hits if h["severity"] in {"strong", "medium"}]
    pattern_summary = {
        "total": len(hits),
        "effective": len(effective),
        "suppressed": len(suppressed),
        "effective_by_name": dict(Counter(h["name"] for h in effective).most_common(20)),
        "suppressed_by_name": dict(Counter(h["name"] for h in suppressed).most_common(20)),
    }
    clusters = find_clusters(effective, scan_text, window=300, min_categories=3)

    # 结构模式
    template_opening = []
    if prose_blocks:
        first = block_text(prose_blocks[0]).strip()
        for rx in TEMPLATE_OPENING:
            if re.search(rx, first):
                template_opening.append({"context": first[:80], "pattern": rx})
                break
    template_closing = []
    if prose_blocks:
        last = block_text(prose_blocks[-1]).strip()
        for rx in TEMPLATE_CLOSING:
            if re.search(rx, last):
                template_closing.append({"context": last[:80], "pattern": rx})
                break

    inline_heading_items = sum(
        1 for b in list_blocks
        if re.match(r"^\s*\*\*[^*]{2,24}\*\*\s*[：:]", block_text(b))
    )
    list_count = len(list_blocks)
    inline_heading_ratio = inline_heading_items / list_count if list_count else 0.0

    placeholder_count = sum(
        len(re.findall(rx, full_text))
        for rx in PLACEHOLDER_PATTERNS
    )
    note_count = len(note_blocks)
    note_ratio = note_chars / max(1, chars + note_chars)
    draft_completeness = prose_chars / max(1, prose_chars + note_chars)
    outline_mode = note_count >= 8 or note_ratio > 0.08 or placeholder_count >= 5

    # 词汇多样性
    cjk = re.findall(r"[\u4e00-\u9fff]", prose_text)
    char_ttr = len(set(cjk)) / len(cjk) if cjk else 0.0
    bigrams = [prose_text[i:i + 2] for i in range(len(prose_text) - 1)]
    bigram_ttr = len(set(bigrams)) / len(bigrams) if bigrams else 0.0
    mattr = _mattr(cjk, 50)

    # 重复
    ng4 = Counter()
    clean_prose = re.sub(r"[^\u4e00-\u9fffA-Za-z0-9]", "", prose_text)
    for i in range(len(clean_prose) - 3):
        ng4[clean_prose[i:i + 4]] += 1
    repeated_ngrams = [(g, n) for g, n in ng4.most_common(20) if n >= 3]

    # 相邻分句重叠
    units = [c for c in clauses if len(c) >= 4]
    overlaps = [jaccard_bigrams(a, b) for a, b in zip(units, units[1:])]
    high_overlap = sum(1 for x in overlaps if x > 0.5)

    # 具体度 / 证据 / 判断 / 边界 / 风险 / 经验
    combined = prose_text + "\n" + list_text
    numbers = [m.group(0).strip() for m in NUMBER_RE.finditer(combined)]
    dates = [m.group(0) for m in DATE_RE.finditer(combined)]
    percents = [m.group(0) for m in PERCENT_RE.finditer(combined)]
    ranges = [m.group(0) for m in RANGE_RE.finditer(combined)]
    en_terms = [m.group(0) for m in EN_TERM_RE.finditer(combined)]
    citations = [m.group(0) for m in CITATION_RE.finditer(combined)]
    proper_nouns = [m.group(0) for m in PROPER_NOUN_RE.finditer(combined)]
    tech_terms = [m.group(0) for m in TECH_TERM_RE.finditer(combined)]
    decisions = [m.group(0) for m in DECISION_RE.finditer(combined)]
    boundaries = [m.group(0) for m in BOUNDARY_RE.finditer(combined)]
    risks = [m.group(0) for m in RISK_RE.finditer(combined)]
    experiences = [m.group(0) for m in EXPERIENCE_RE.finditer(combined)]
    first_person = [m.group(0) for m in FIRST_PERSON_RE.finditer(combined)]
    claims = [m.group(0) for m in CLAIM_RE.finditer(combined)]
    balances = [m.group(0) for m in BALANCE_RE.finditer(combined)]
    boosters = [m.group(0) for m in re.finditer("|".join(map(re.escape, BOOSTER_WORDS)), combined)]
    hedges = [m.group(0) for m in re.finditer("|".join(map(re.escape, HEDGE_WORDS)), combined)]
    vague = [h for h in hits if h["category"] == "vague_attribution" and h["severity"] != "low"]
    meta = [h for h in hits if h["category"] == "meta" and h["severity"] != "low"]

    # 句长 / 段落 / 列表
    sent_mean = statistics.mean(sentence_lengths) if sentence_lengths else 0.0
    sent_std = statistics.pstdev(sentence_lengths) if len(sentence_lengths) > 1 else 0.0
    sent_cv = cv(sentence_lengths)
    para_cv = cv(para_lengths)
    list_cv = cv(list_lengths) if len(list_lengths) >= 3 else 0.0
    long_sentence_ratio = sum(1 for n in sentence_lengths if n > 60) / len(sentence_lengths) if sentence_lengths else 0.0
    short_sentence_ratio = sum(1 for n in sentence_lengths if n <= 12) / len(sentence_lengths) if sentence_lengths else 0.0
    sentence_burstiness = (sent_std - sent_mean) / (sent_std + sent_mean) if (sent_std + sent_mean) else 0.0

    # 句首 / 段首多样性
    sent_openings = [s[:2] for s in sentences if len(s) >= 2]
    para_openings = [block_text(b).strip()[:4] for b in prose_blocks if len(block_text(b).strip()) >= 4]
    sent_opening_entropy = entropy(sent_openings)
    para_opening_entropy = entropy(para_openings)

    # 体裁与分节判断
    detected_genre = detect_genre(genre, path.stem, heading_text, prose_text[:2000])
    first_heading = heading_text.strip().splitlines()[0] if heading_text.strip() else ""
    first_headings = "\n".join(block_text(b).strip() for b in heading_blocks[:5])
    section_mode = bool(re.search(r"(?m)^\d+(?:\.\d+){1,5}\s+", first_headings)) or bool(
        re.match(r"^\d+(?:\.\d+){1,5}\s+", path.stem.strip())
    )
    genre_fit, missing = genre_fit_score(detected_genre, heading_text + "\n" + prose_text, section_mode=section_mode)

    # 段落极值与具体组件
    max_para = max(para_lengths) if para_lengths else 0
    long_para_ratio = sum(1 for n in para_lengths if n > 300) / len(para_lengths) if para_lengths else 0.0
    concrete_components = [m.group(0) for m in CONCRETE_COMPONENT_RE.finditer(combined)]
    file_paths = [m.group(0) for m in FILE_PATH_RE.finditer(combined)]
    code_refs = [m.group(0) for m in CODE_REF_RE.finditer(combined)]
    table_count = len(table_blocks)

    # 分数
    specificity = score_specificity(chars, numbers, en_terms, tech_terms, citations, proper_nouns, concrete_components)
    judgment = score_judgment(chars, decisions, boundaries, risks, balances, boosters, hedges)
    argument = score_argument(blocks, prose_text + "\n" + list_text)
    evidence = score_evidence(chars, citations, numbers, concrete_components, proper_nouns, table_count, combined, file_paths, code_refs)
    boundary = score_boundary(chars, boundaries, risks, combined)
    readability = score_readability(sent_cv, long_sentence_ratio, sent_mean)
    structure = score_structure(para_cv, list_cv, sent_opening_entropy, para_opening_entropy,
                                template_opening, template_closing, inline_heading_ratio,
                                note_ratio, draft_completeness, len(heading_blocks), note_count, detected_genre)
    syntax = score_syntax(sent_cv, long_sentence_ratio, hits, chars, clauses, high_overlap)
    perspective = score_perspective(chars, experiences, first_person, citations, vague, meta, balances, boosters, file_paths)
    actionability = score_actionability(chars, decisions, combined)
    usability = score_usability(note_ratio, placeholder_count, template_opening, template_closing, len(prose_blocks), len(heading_blocks), outline_mode)
    template_risk = score_template_risk(specificity, judgment, structure, syntax, perspective, usability)

    # 块摘要
    block_summary = {
        "prose_paragraphs": len(prose_blocks),
        "list_items": len(list_blocks),
        "headings": len(heading_blocks),
        "tables": len(table_blocks),
        "notes": len(note_blocks),
        "chars": chars,
        "prose_chars": prose_chars,
        "note_chars": note_chars,
        "note_ratio": round(note_ratio, 3),
        "draft_completeness": round(draft_completeness, 3),
        "placeholder_count": placeholder_count,
        "max_paragraph_length": max_para,
        "long_paragraph_ratio": round(long_para_ratio, 2),
        "section_mode": section_mode,
        "outline_mode": outline_mode,
    }

    quality = {
        "具体度": specificity,
        "判断质量": judgment,
        "论证主线": argument,
        "证据承载": evidence,
        "边界质量": boundary,
        "结构节奏": structure,
        "可读性": readability,
        "句式词汇": syntax,
        "视角可信": perspective,
        "体裁适配": genre_fit,
        "可执行性": actionability,
        "可直接使用": usability,
    }
    overall = overall_quality(quality, detected_genre)
    quad = quadrant(overall, template_risk)

    # 诊断建议
    advice = build_advice(hits, quality, template_opening, template_closing, missing,
                          detected_genre, note_ratio, draft_completeness)

    return {
        "meta": {
            "file": str(path),
            "genre": detected_genre,
            "chars": chars,
            "sentences": len(sentence_lengths),
            "paragraphs": len(para_lengths),
            "list_items": len(list_blocks),
            "headings": len(heading_blocks),
            "notes": len(note_blocks),
            "section_mode": section_mode,
            "outline_mode": outline_mode,
            "confidence": confidence_level(chars, detected_genre, note_ratio),
        },
        "summary": {
            "template_risk": template_risk,
            "risk_label": risk_label(template_risk),
            "overall_quality": overall,
            "delivery_readiness": min(overall, 55) if outline_mode else round(overall * (0.7 + 0.3 * draft_completeness) * (1 - min(0.3, note_ratio)), 1),
            "outline_mode": outline_mode,
            "quadrant": quad,
            "quality_scores": quality,
            "pattern_summary": pattern_summary,
            "high_confidence_clusters": len(clusters),
            "verdict": build_verdict(overall, template_risk, quad, quality, note_ratio, draft_completeness, outline_mode, detected_genre),
        },
        "metrics": {
            "sentence": {
                "mean": round(sent_mean, 1), "stdev": round(sent_std, 1),
                "cv": round(sent_cv, 2), "burstiness": round(sentence_burstiness, 2),
                "min": min(sentence_lengths) if sentence_lengths else 0,
                "max": max(sentence_lengths) if sentence_lengths else 0,
                "p25": percentile(sentence_lengths, 0.25),
                "p75": percentile(sentence_lengths, 0.75),
                "long_ratio": round(long_sentence_ratio, 2),
                "short_ratio": round(short_sentence_ratio, 2),
            },
            "paragraph": {
                "mean": round(statistics.mean(para_lengths), 1) if para_lengths else 0,
                "stdev": round(statistics.pstdev(para_lengths), 1) if len(para_lengths) > 1 else 0,
                "cv": round(para_cv, 2),
                "min": min(para_lengths) if para_lengths else 0,
                "max": max(para_lengths) if para_lengths else 0,
                "long_ratio": round(long_para_ratio, 2),
            },
            "list": {
                "count": len(list_lengths),
                "mean": round(statistics.mean(list_lengths), 1) if list_lengths else 0,
                "cv": round(list_cv, 2),
                "inline_heading_ratio": round(inline_heading_ratio, 2),
            },
            "lexical": {
                "char_ttr": round(char_ttr, 3),
                "bigram_ttr": round(bigram_ttr, 3),
                "mattr50": round(mattr, 3),
                "repeated_4grams": repeated_ngrams[:10],
            },
            "density_per_1000": {
                "numbers": per_1000(len(numbers), chars),
                "dates": per_1000(len(dates), chars),
                "percents": per_1000(len(percents), chars),
                "ranges": per_1000(len(ranges), chars),
                "english_terms": per_1000(len(en_terms), chars),
                "citations": per_1000(len(citations), chars),
                "file_paths": per_1000(len(file_paths), chars),
                "code_refs": per_1000(len(code_refs), chars),
                "proper_nouns": per_1000(len(proper_nouns), chars),
                "tech_terms": per_1000(len(tech_terms), chars),
                "decisions": per_1000(len(decisions), chars),
                "boundaries": per_1000(len(boundaries), chars),
                "risks": per_1000(len(risks), chars),
                "experiences": per_1000(len(experiences), chars),
                "first_person": per_1000(len(first_person), chars),
                "claims": per_1000(len(claims), chars),
                "balances": per_1000(len(balances), chars),
                "boosters": per_1000(len(boosters), chars),
                "hedges": per_1000(len(hedges), chars),
            },
            "repetition": {
                "adjacent_clause_mean_overlap": round(statistics.mean(overlaps), 3) if overlaps else 0,
                "adjacent_clause_max_overlap": round(max(overlaps), 3) if overlaps else 0,
                "high_overlap_pairs": high_overlap,
            },
            "structure": {
                "template_opening": template_opening,
                "template_closing": template_closing,
                "inline_heading_items": inline_heading_items,
            },
            "opening_diversity": {
                "sentence_entropy": round(sent_opening_entropy, 2),
                "paragraph_entropy": round(para_opening_entropy, 2),
            },
            "genre_missing_elements": missing,
        },
        "blocks": block_summary,
        "pattern_hits": hits,
        "pattern_summary": pattern_summary,
        "clusters": clusters,
        "advice": advice,
        "caveats": [
            "本报告是编辑诊断，不是作者身份检测；不能用分数断定文本由 AI 或人类撰写。",
            "结构严谨的真人文档也可能句长波动小；技术术语、引用和规范表达不应机械删除。",
            "软性抽象词只在“未落到具体对象/结果”时计为风险；标题、表格、引号内已降级。",
            "docx 提取不包含文本框、批注、修订痕迹和部分图表内容，长文档需人工核对。",
            "提纲、工作稿、汇编材料的成稿度低，不能按成稿的同一把尺子评分。",
        ],
    }


def _mattr(tokens: list[str], window: int) -> float:
    if len(tokens) < window:
        return len(set(tokens)) / len(tokens) if tokens else 0.0
    vals = []
    for i in range(len(tokens) - window + 1):
        w = tokens[i:i + window]
        vals.append(len(set(w)) / window)
    return statistics.mean(vals) if vals else 0.0


def detect_genre(requested: str, stem: str, headings: str, intro: str) -> str:
    if requested and requested != "auto":
        return requested
    text = stem + "\n" + headings[:1000] + "\n" + intro[:1000]
    best, best_score = "unknown", 0
    for g, kws in GENRE_KEYWORDS.items():
        score = sum(text.count(k) for k in kws)
        if score > best_score:
            best, best_score = g, score
    return best if best_score > 0 else "unknown"


def genre_fit_score(genre: str, text: str, section_mode: bool = False) -> tuple[float, list[str]]:
    req = SECTION_ELEMENTS.get(genre) if section_mode else REQUIRED_ELEMENTS.get(genre)
    if not req:
        return 60.0, []
    found, missing = 0, []
    for name, kws in req.items():
        if any(k in text for k in kws):
            found += 1
        else:
            missing.append(name)
    return round(30 + 70 * found / len(req), 1), missing


def score_specificity(chars: int, numbers, en_terms, tech_terms, citations, proper_nouns, concrete_components) -> float:
    # 用“唯一术语/组件”而不是总次数，避免“智能体”这类高频词把具体度刷高。
    raw = (4 * per_1000(len(numbers), chars)
           + 1.5 * per_1000(len(set(en_terms)), chars)
           + 0.6 * per_1000(len(set(tech_terms)), chars)
           + 2.0 * per_1000(len(set(concrete_components)), chars)
           + 8 * per_1000(len(citations), chars)
           + 3 * per_1000(len(set(proper_nouns)), chars))
    return saturate(raw, 55)


def score_judgment(chars: int, decisions, boundaries, risks, balances, boosters, hedges) -> float:
    raw = (10 * per_1000(len(decisions), chars)
           + 8 * per_1000(len(boundaries), chars)
           + 5 * per_1000(len(risks), chars)
           - 6 * per_1000(len(balances), chars)
           - 3 * per_1000(len(boosters), chars)
           - 1 * max(0, per_1000(len(hedges), chars) - 8))
    return saturate(raw, 35)


def score_structure(para_cv: float, list_cv: float, sent_open_entropy: float, para_open_entropy: float,
                    template_opening: list, template_closing: list, inline_heading_ratio: float,
                    note_ratio: float, draft_completeness: float, heading_count: int, note_count: int,
                    genre: str = "unknown") -> float:
    para_cv = round(para_cv, 1)
    list_cv = round(list_cv, 1)
    score = 55.0
    if para_cv >= 0.8:
        score += 20
    elif para_cv >= 0.6:
        score += 12
    elif para_cv >= 0.4:
        score += 5
    else:
        score -= 10
    if list_cv >= 0.6:
        score += 8
    elif list_cv >= 0.35:
        score += 3
    elif list_cv > 0:
        score -= 8
    if sent_open_entropy >= 4.0:
        score += 8
    elif sent_open_entropy >= 3.0:
        score += 4
    else:
        score -= 5
    if para_open_entropy >= 3.0:
        score += 4
    elif para_open_entropy < 2.0 and heading_count > 3:
        score -= 5
    if template_opening:
        score -= 12
    if template_closing:
        score -= 10
    if inline_heading_ratio > 0.5:
        score -= 3 if genre in {"discussion", "brainstorm", "minutes"} else 10
    if note_ratio > 0.1:
        score -= 20
    if note_count >= 8:
        score -= 25
    if draft_completeness < 0.8:
        score -= 15
    return round(max(0, min(100, score)), 1)


def score_syntax(sent_cv: float, long_ratio: float, hits: list[dict], chars: int, clauses: list[str], high_overlap: int) -> float:
    sent_cv = round(sent_cv, 1)
    long_ratio = round(long_ratio, 2)
    score = 65.0
    if sent_cv >= 0.8:
        score += 20
    elif sent_cv >= 0.6:
        score += 12
    elif sent_cv >= 0.45:
        score += 4
    else:
        score -= 10
    if long_ratio > 0.6:
        score -= 10
    elif long_ratio > 0.4:
        score -= 5
    l2 = [h for h in hits if h["layer"] in {"L2", "translationese"} and h["severity"] != "low"]
    dens = per_1000(len(l2), chars)
    score -= min(30, dens * 8)
    if high_overlap >= 3:
        score -= 8
    return round(max(0, min(100, score)), 1)


def score_perspective(chars: int, experiences, first_person, citations, vague, meta, balances, boosters, file_paths=()) -> float:
    score = 35.0
    score += min(25, per_1000(len(experiences), chars) * 4)
    score += min(15, per_1000(len(first_person), chars) * 3)
    score += min(15, per_1000(len(citations), chars) * 5)
    score += min(12, per_1000(len(file_paths), chars) * 4)
    score -= min(25, len(vague) / max(1, chars) * 1000 * 8)
    score -= min(10, len(meta) / max(1, chars) * 1000 * 3)
    score -= min(10, per_1000(len(balances), chars) * 3)
    score -= min(15, per_1000(len(boosters), chars) * 4)
    return round(max(0, min(100, score)), 1)


def score_usability(note_ratio: float, placeholders: int, template_opening: list, template_closing: list,
                    prose_count: int, heading_count: int, outline_mode: bool = False) -> float:
    score = 85.0
    if note_ratio > 0.1:
        score -= 30
    if placeholders:
        score -= min(25, placeholders * 5)
    if template_opening:
        score -= 8
    if template_closing:
        score -= 8
    if prose_count < 3 and heading_count > 5:
        score -= 10
    if outline_mode:
        score = min(score, 40)
    return round(max(0, min(100, score)), 1)


def score_template_risk(specificity: float, judgment: float, structure: float, syntax: float,
                        perspective: float, usability: float) -> float:
    risk = (0.20 * (100 - specificity)
            + 0.22 * (100 - judgment)
            + 0.15 * (100 - structure)
            + 0.15 * (100 - syntax)
            + 0.15 * (100 - perspective)
            + 0.13 * (100 - usability))
    return round(max(0, min(100, risk)), 1)


def split_sections(blocks: list[dict]) -> list[tuple[str, str]]:
    """按二级及以下标题切分正文，返回 (标题, 正文)。"""
    sections: list[tuple[str, str]] = []
    cur_title = "（开头）"
    cur_text: list[str] = []
    for b in blocks:
        if b["type"] == "heading" and int(b.get("level", 1)) >= 2:
            if cur_text or cur_title != "（开头）":
                sections.append((cur_title, "\n".join(cur_text)))
            cur_title = block_text(b).strip()
            cur_text = []
        elif b["type"] in {"paragraph", "list_item", "quote"}:
            cur_text.append(block_text(b))
    if cur_text or cur_title != "（开头）":
        sections.append((cur_title, "\n".join(cur_text)))
    return [(t, x) for t, x in sections if content_len(x) >= 40]


def score_argument(blocks: list[dict], full_text: str) -> float:
    groups = {
        "问题": ["问题", "障碍", "挑战", "瓶颈", "壁垒", "痛点", "现状", "不足", "风险"],
        "机制": ["机制", "原理", "通过", "采用", "流程", "步骤", "如何", "方式", "设计"],
        "价值": ["价值", "收益", "效果", "降低", "提升", "改善", "减少", "成本"],
        "证据": ["数据", "指标", "测试", "验证", "案例", "试点", "实测", "口径"],
        "边界": ["前提", "边界", "条件", "不适用", "取决于", "限制", "风险", "代价"],
        "结论": ["结论", "建议", "判断", "因此", "所以", "综合来看", "综上"],
    }
    found = sum(1 for kws in groups.values() if any(k in full_text for k in kws))
    overall = 25 + 75 * found / len(groups)
    sections = split_sections(blocks)
    if sections:
        chain_groups = [
            groups["问题"], groups["机制"], groups["价值"], groups["证据"],
        ]
        scores = []
        for _, body in sections:
            hit = sum(1 for kws in chain_groups if any(k in body for k in kws))
            scores.append(hit / len(chain_groups))
        section_score = 100 * statistics.mean(scores) if scores else overall
    else:
        section_score = overall
    score = 0.45 * overall + 0.55 * section_score
    if re.search(r"问题[—\-–]机制[—\-–]价值[—\-–]指标|问题[—\-–]机制[—\-–]价值", full_text):
        score += 5
    if "结论" not in full_text and len(full_text) > 1500:
        score -= 5
    return round(max(0, min(100, score)), 1)


def score_evidence(chars: int, citations, numbers, concrete_components, proper_nouns, table_count: int, full_text: str, file_paths, code_refs) -> float:
    raw = (8 * per_1000(len(citations), chars)
           + 3 * per_1000(len(numbers), chars)
           + 2 * per_1000(len(concrete_components), chars)
           + 2 * per_1000(len(proper_nouns), chars)
           + 5 * per_1000(len(file_paths), chars)
           + 2 * per_1000(len(code_refs), chars))
    score = saturate(raw, 60)
    if table_count:
        score = min(100, score + 8)
    if re.search(r"(?:数据口径|统计口径|截止|来源|未经|未验证|样本|样本量|置信|误差)", full_text):
        score = min(100, score + 6)
    return round(score, 1)


def score_boundary(chars: int, boundaries, risks, full_text: str) -> float:
    raw = 10 * per_1000(len(boundaries), chars) + 6 * per_1000(len(risks), chars)
    score = saturate(raw, 28)
    if re.search(r"(?:不适用|除外|仅当|只有[^。！？；\n]{0,20}才|取决于|前提是|边界)", full_text):
        score = min(100, score + 8)
    return round(score, 1)


def score_readability(sent_cv: float, long_ratio: float, sent_mean: float) -> float:
    sent_cv = round(sent_cv, 1)
    long_ratio = round(long_ratio, 2)
    score = 60.0
    if sent_cv >= 0.6:
        score += 15
    elif sent_cv >= 0.45:
        score += 8
    else:
        score -= 10
    if long_ratio < 0.15:
        score += 15
    elif long_ratio <= 0.3:
        score += 5
    elif long_ratio > 0.4:
        score -= 10
    if 18 <= sent_mean <= 45:
        score += 10
    elif sent_mean > 55:
        score -= 10
    elif sent_mean < 12:
        score -= 5
    return round(max(0, min(100, score)), 1)


def score_actionability(chars: int, decisions, full_text: str) -> float:
    owners = re.findall(r"(?:责任人|负责人|截止|之前完成|下周|下月|本月底|时间点|里程碑|行动项)", full_text)
    requests = re.findall(r"(?:需要.{0,6}决策|请.{0,6}批准|请.{0,6}确认|阻塞|求助|待决策)", full_text)
    raw = (8 * per_1000(len(decisions), chars)
           + 10 * per_1000(len(owners), chars)
           + 10 * per_1000(len(requests), chars))
    return saturate(raw, 45)


def overall_quality(scores: dict[str, float], genre: str) -> float:
    weights = {
        "具体度": 0.16, "判断质量": 0.17, "论证主线": 0.16, "证据承载": 0.14,
        "边界质量": 0.10, "结构节奏": 0.08, "可读性": 0.06, "视角可信": 0.05,
        "体裁适配": 0.05, "可执行性": 0.03,
    }
    if genre in {"report", "weekly", "minutes", "email"}:
        weights.update({"可执行性": 0.10, "证据承载": 0.10, "论证主线": 0.11})
    if genre in {"whitepaper", "academic"}:
        weights.update({"证据承载": 0.18, "论证主线": 0.18, "可执行性": 0.01})
    if genre == "discussion":
        weights.update({"证据承载": 0.18, "视角可信": 0.15, "判断质量": 0.15, "具体度": 0.12,
                        "论证主线": 0.10, "边界质量": 0.08, "结构节奏": 0.08, "可读性": 0.06,
                        "体裁适配": 0.05, "可执行性": 0.03})
    if genre == "brainstorm":
        weights.update({"判断质量": 0.20, "具体度": 0.15, "论证主线": 0.15, "可执行性": 0.12,
                        "边界质量": 0.10, "证据承载": 0.08, "结构节奏": 0.08, "可读性": 0.05,
                        "视角可信": 0.04, "体裁适配": 0.03})
    if genre == "analysis":
        weights.update({"证据承载": 0.18, "判断质量": 0.18, "论证主线": 0.14, "具体度": 0.14,
                        "边界质量": 0.10, "结构节奏": 0.08, "可读性": 0.06, "视角可信": 0.05,
                        "体裁适配": 0.04, "可执行性": 0.03})
    total = sum(weights.values())
    weighted = sum(scores.get(k, 0) * w for k, w in weights.items()) / total
    return round(max(0, min(100, weighted)), 1)


def quadrant(quality: float, surface_risk: float) -> str:
    if quality >= 70:
        q = "内容强"
    elif quality >= 55:
        q = "内容中等"
    else:
        q = "内容弱"
    if surface_risk <= 30:
        s = "表面干净"
    elif surface_risk <= 55:
        s = "表面有套路"
    else:
        s = "表面套路重"
    return f"{q} / {s}"


def risk_label(score: float) -> str:
    if score <= 30:
        return "低"
    if score <= 55:
        return "中"
    return "高"


def confidence_level(chars: int, genre: str, note_ratio: float) -> str:
    if chars < 400 or note_ratio > 0.3:
        return "低"
    if chars < 1500 or genre == "unknown":
        return "中"
    return "高"


def build_verdict(overall: float, surface_risk: float, quad: str, quality: dict, note_ratio: float, completeness: float, outline_mode: bool, genre: str = "unknown") -> str:
    if outline_mode:
        return "这不是成稿：检测到大量编写思路/待补标注或提纲块；先把提纲扩写成有事实、论证和结论的正文，再做语言层去味。"
    exploratory = genre in {"discussion", "brainstorm"}
    if exploratory:
        if surface_risk > 45:
            return "探索型文档：观点/方向有内容，但套路化表达明显；清理否定式对比、极致化表达和黑话，保留具体经验、源码证据和判断；转为正式文档前补数据、代价和边界。"
        return "探索型文档：观点/方向有内容，但正式文档所需的证据、边界和取舍不足；转为正式文档前补齐，不要直接当交付稿。"
    weak = [k for k in ("具体度", "证据承载", "论证主线", "判断质量", "边界质量") if quality.get(k, 100) < 55]
    if overall >= 70 and surface_risk <= 30:
        if weak:
            return f"内容有实质，表面信号少；但{'、'.join(weak)}偏弱，建议定向补证据/论证，不必全文重写。"
        return "整体可用：内容有实质，表面信号少；只做定向清理和人工复核，不要为去味重写。"
    if overall >= 70:
        base = "内容有实质，但套路化表达拉低可信度；优先清理否定式对比、空泛排比、冒号定义和模板首尾，保留事实与判断。"
        if weak:
            base += f" 另外{'、'.join(weak)}偏弱，先补内容再清套路。"
        return base
    if overall >= 55 and surface_risk <= 30:
        return "内容中等、表面干净：最容易被误判为“已经改好”，但论证、证据或判断不足；先补事实和边界，不要只做同义词替换。"
    if overall >= 55:
        return "内容中等且套路明显：按 D→L4→L3→L2→L1 改，先补论证和证据，再清理句式与词汇。"
    return "内容与表面都需要重做：按 D→L4→L3→L2→L1 重写，先补论证再改语言。"


def build_advice(hits: list[dict], quality: dict, template_opening: list, template_closing: list,
                 missing: list[str], genre: str, note_ratio: float, completeness: float) -> list[str]:
    advice = []
    if note_ratio > 0.1 or completeness < 0.8:
        advice.append("先完成“提纲→成稿”：把方括号编写思路、待补项转成正文，补齐事实、数据和论证。")
    if quality["具体度"] < 55:
        advice.append("具体度不足：优先补对象、动作、数字、日期、来源和结果；没有数据就标“需补充”，不要编造。")
    if quality["判断质量"] < 55:
        advice.append("判断质量不足：补取舍、优先级、代价、适用条件和反例，删掉“既要也要”的平衡句。")
    if quality.get("论证主线", 100) < 55:
        advice.append("论证主线不足：先写清“要回答什么问题”，让每节承担问题—机制—价值—指标中的一环。")
    if quality.get("证据承载", 100) < 55:
        advice.append("证据不足：关键判断后补数据、案例、测试结果或明确来源；没有证据的结论标“需补充”。")
    if quality.get("边界质量", 100) < 55:
        advice.append("边界不足：补前提、适用条件、例外、风险和代价，避免无条件全称断言。")
    if quality.get("可读性", 100) < 55:
        advice.append("可读性偏弱：拆长句、减少一逗到底，让长短句服务表达，而不是均匀铺排。")
    if quality["结构节奏"] < 55:
        advice.append("结构节奏偏机械：按内容重要性分配详略，打破等长段落、等长列表和“标签+冒号”清单。")
    if quality["句式词汇"] < 55:
        advice.append("句式词汇偏模板：处理句长均一、否定式排比、冒号定义、伪深度句尾和翻译腔。")
    if quality["视角可信"] < 55:
        advice.append("视角不可信：补“谁在什么条件下基于什么依据做出判断”，删掉无出处的全知断言。")
    if missing:
        advice.append(f"体裁必需件可能缺失（{genre}）：{'、'.join(missing)}；按文档功能补齐，不要为去味删除必需件。")
    if template_opening:
        advice.append("删除模板化开头，第一段直接给问题、结论或核心主张。")
    if template_closing:
        advice.append("删除总结升华式结尾，收在具体结论、行动项、责任人或遗留风险上。")
    strong = [h for h in hits if h["severity"] == "strong"]
    if strong:
        top = Counter(h["name"] for h in strong).most_common(5)
        advice.append("强信号优先处理：" + "、".join(f"{n}×{c}" for n, c in top) + "。")
    if not advice:
        advice.append("未发现大面积模板化信号；按体裁必需件和事实保真做最终人工复核即可。")
    return advice


# ---------------------------------------------------------------------------
# 输出
# ---------------------------------------------------------------------------

def print_report(report: dict, explain: bool = False, max_hits: int = 20) -> None:
    meta, summary, metrics = report["meta"], report["summary"], report["metrics"]
    print("=" * 60)
    print("中文技术文档 AI 味 / 模板化风险扫描（v2）")
    print("=" * 60)
    print(f"文件        : {meta['file']}")
    print(f"体裁        : {meta['genre']}    置信度: {meta['confidence']}")
    print(f"字符/句/段  : {meta['chars']} / {meta['sentences']} / {meta['paragraphs']}")
    print(f"列表/标题/注: {meta['list_items']} / {meta['headings']} / {meta['notes']}")
    print("-" * 60)
    print(f"模板化风险  : {summary['template_risk']} / 100（{summary['risk_label']}）")
    print(f"整体质量    : {summary['overall_quality']} / 100")
    print(f"诊断象限    : {summary['quadrant']}")
    print(f"判断        : {summary['verdict']}")
    print("-" * 60)
    print("正向质量（0-100，越高越好）")
    for k, v in summary["quality_scores"].items():
        print(f"  {k:<8}: {v}")
    print("-" * 60)
    print("关键指标")
    s, p, l = metrics["sentence"], metrics["paragraph"], metrics["list"]
    print(f"  句长均值/标准差/CV: {s['mean']} / {s['stdev']} / {s['cv']}   长句占比: {s['long_ratio']:.0%}")
    print(f"  段长均值/CV      : {p['mean']} / {p['cv']}")
    print(f"  列表项数/CV      : {l['count']} / {l['cv']}   行内标题占比: {l['inline_heading_ratio']:.0%}")
    print(f"  词汇多样性 MATTR : {metrics['lexical']['mattr50']}")
    d = metrics["density_per_1000"]
    print(f"  每千字：数字 {d['numbers']} / 英文术语 {d['english_terms']} / 引用 {d['citations']} / 判断 {d['decisions']} / 边界 {d['boundaries']} / 经验 {d['experiences']}")
    print(f"  相邻分句平均重叠 : {metrics['repetition']['adjacent_clause_mean_overlap']}")
    ps = summary.get("pattern_summary", {})
    print(f"  模式命中         : 有效 {ps.get('effective', 0)} / 已抑制 {ps.get('suppressed', 0)} / 总计 {ps.get('total', 0)}")
    print(f"  高置信套路簇     : {summary.get('high_confidence_clusters', 0)}（300 字内 ≥3 类信号）")
    print("-" * 60)
    print("诊断建议")
    for i, a in enumerate(report["advice"], 1):
        print(f"  {i}. {a}")
    if explain:
        print("-" * 60)
        print(f"模式命中（按严重度排序，最多 {max_hits} 条）")
        order = {"strong": 0, "high": 1, "medium": 2, "low": 3}
        for h in sorted(report["pattern_hits"], key=lambda x: (order.get(x["severity"], 9), x["start"]))[:max_hits]:
            print(f"  [{h['severity']:<6}] {h['name']} | {h['context']}")
            if h.get("reason"):
                print(f"           原因：{h['reason']}")
    print("=" * 60)
    print("提示：分数是编辑诊断，不是作者身份检测。技术术语、引用和规范表达需人工复核。")


def main() -> int:
    ap = argparse.ArgumentParser(description="中文技术文档 AI 味 / 模板化风险扫描 v2")
    ap.add_argument("file", type=Path, help="docx / md / txt / html")
    ap.add_argument("--json", action="store_true", help="输出 JSON")
    ap.add_argument("--genre", default="auto", choices=["auto"] + sorted(REQUIRED_ELEMENTS.keys()))
    ap.add_argument("--paragraph-mode", default="auto", choices=["auto", "blank", "line"])
    ap.add_argument("--explain", action="store_true", help="打印命中上下文")
    ap.add_argument("--max-hits", type=int, default=20)
    ap.add_argument("--baseline", type=Path, default=None, help="对比基线 JSON")
    args = ap.parse_args()

    if not args.file.exists():
        print(f"文件不存在：{args.file}", file=sys.stderr)
        return 1
    try:
        report = analyze(args.file, genre=args.genre, paragraph_mode=args.paragraph_mode)
    except Exception as exc:
        print(f"分析失败：{exc}", file=sys.stderr)
        return 2

    if args.baseline and args.baseline.exists():
        base = json.loads(args.baseline.read_text(encoding="utf-8"))
        bs = base.get("summary", {})
        print("=" * 60)
        print("与基线对比")
        print("=" * 60)
        print(f"模板化风险: {bs.get('template_risk')} -> {report['summary']['template_risk']}")
        for k, v in report["summary"]["quality_scores"].items():
            bv = bs.get("quality_scores", {}).get(k)
            if bv is not None:
                print(f"  {k:<8}: {bv} -> {v}  ({v - bv:+.1f})")
        print("=" * 60)

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print_report(report, explain=args.explain, max_hits=args.max_hits)
    return 0


if __name__ == "__main__":
    sys.exit(main())
