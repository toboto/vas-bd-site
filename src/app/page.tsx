"use client";
import { useEffect, useRef, useState } from "react";
import {
  AudioLines,
  Play,
  PhoneCall,
  MessageCircle,
  FileCheck2,
  Download,
  Check,
  ChevronDown,
  Menu,
  X,
  Smartphone,
  Cloud,
  Monitor,
  ListChecks,
  Headphones,
  Users,
  SlidersHorizontal,
} from "lucide-react";
import RecordingStudio from "../components/RecordingStudio";

const capabilities = [
  {
    icon: PhoneCall,
    title: "本店号码外呼",
    short: "熟悉的号码，更亲近的触达",
    description: "使用门店自有手机号联系客户。AI 话机在门店本地部署，插入 SIM 卡、通电联网即可使用。",
    points: ["门店自有手机号，无需共用号码", "本地话机部署，连接云端 AI 引擎", "无需单独搭建呼叫中心"],
    label: "本店号码",
    result: "把门店已有的客户关系，延续到每一次通话。",
  },
  {
    icon: MessageCircle,
    title: "真人感对话",
    short: "听得懂，也接得住话",
    description: "支持智能打断与自然续接，融入维修、车险与年检知识，让沟通更贴近汽车服务业务。",
    points: ["智能识别插话，让客户充分表达", "自然衔接，减少机械式停顿", "围绕汽服业务解答常见问题"],
    label: "自然沟通",
    result: "让客户说清诉求，让下一步跟进更有方向。",
  },
  {
    icon: FileCheck2,
    title: "线索自动整理",
    short: "打完电话，重点也留下",
    description: "通话后自动生成摘要、意向等级与跟进建议，提取车牌、到期时间和报价诉求等关键信息。",
    points: ["通话摘要、意向等级与跟进建议", "高意向客户进入营销线索池", "关键信息结构化，支持 Excel 导出"],
    label: "线索沉淀",
    result: "门店人员聚焦有意向的客户，把精力用在跟进上。",
  },
];
const faqs = [
  [
    "这是单独的话机，还是一套系统？",
    "米米智能外呼由本地 AI 话机、云端 AI 引擎和 Web 管理平台组成。话机负责使用门店自有 SIM 卡号码外呼，AI 引擎完成对话，管理平台组织计划并查看线索。",
  ],
  [
    "可以用在哪些汽车服务场景？",
    "可以围绕车险续保、服务回访、活动通知、保养提醒、流失客户召回等业务开展客户触达。你可以在上方试听不同场景的录音，了解对话方式。",
  ],
  [
    "通话后，门店如何跟进？",
    "系统自动整理通话摘要、意向等级、客户情绪和跟进建议，提取关键信息；符合条件的客户进入营销线索池，供门店人员进一步联系。",
  ],
  [
    "这里的录音可以直接试听吗？",
    "可以。点击对应场景后播放，支持调整进度、音量和播放速度。每次仅播放一段录音，切换场景时会停止上一段。",
  ],
];
export default function Home() {
  const [active, setActive] = useState(0);
  const [menu, setMenu] = useState(false);
  const headerRef = useRef<HTMLElement>(null);
  const menuButton = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    if (!menu) return;
    const dismissOutside = (event: Event) => {
      if (!headerRef.current?.contains(event.target as Node)) setMenu(false);
    };
    const dismissOnEscape = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        setMenu(false);
        menuButton.current?.focus();
      }
    };
    document.addEventListener("pointerdown", dismissOutside);
    document.addEventListener("focusin", dismissOutside);
    document.addEventListener("keydown", dismissOnEscape);
    return () => {
      document.removeEventListener("pointerdown", dismissOutside);
      document.removeEventListener("focusin", dismissOutside);
      document.removeEventListener("keydown", dismissOnEscape);
    };
  }, [menu]);
  const feature = capabilities[active];
  const FeatureIcon = feature.icon;
  return (
    <>
      <header className="site-header" ref={headerRef}>
        <div className="shell header-inner">
          <a href="#" className="brand" aria-label="米米智能外呼首页" onClick={() => setMenu(false)}>
            <span className="brand-mark">
              <AudioLines strokeWidth={1.5} />
            </span>
            <span>
              米米<span className="brand-sub">智能外呼</span>
            </span>
          </a>
          <nav id="main-navigation" aria-label="主导航" className={menu ? "navigation open" : "navigation"}>
            {[
              ["产品优势", "#product"],
              ["场景试听", "#listen"],
              ["使用流程", "#workflow"],
              ["常见问题", "#faq"],
            ].map(([label, href]) => (
              <a key={href} href={href} onClick={() => setMenu(false)}>
                {label}
              </a>
            ))}
          </nav>
          <a href="#listen" className="button primary header-cta" onClick={() => setMenu(false)}>
            <Headphones size={17} strokeWidth={1.5} />
            试听实际对话
          </a>
          <button
            className="mobile-menu"
            ref={menuButton}
            aria-controls="main-navigation"
            onClick={() => setMenu(!menu)}
            aria-expanded={menu}
            aria-label={menu ? "收起导航" : "展开导航"}
          >
            {menu ? <X /> : <Menu />}
          </button>
        </div>
      </header>
      <main>
        <section className="hero">
          <div className="hero-image">
            <img
              src="/images/product-hero.webp"
              alt="米米智能外呼 AI 话机，银白色盒子置于浅蓝色展示台，背景为汽车服务车间"
              fetchPriority="high"
            />
          </div>
          <div className="shell hero-content">
            <div className="hero-copy">
              <p className="eyebrow">
                <span />
                专为汽车服务场景打造
              </p>
              <h1>
                米米智能外呼小盒子
                <br />
                <span>接起门店生意新机会</span>
              </h1>
              <p className="hero-description">
                把客户触达交给 AI，
                <br className="desktop-break" />
                把门店的时间留给跟进与服务。
              </p>
              <div className="hero-actions">
                <a className="button primary" href="#listen">
                  <Play size={17} strokeWidth={1.5} fill="currentColor" />
                  听听它怎么说
                </a>
                <a
                  className="button secondary"
                  href="/product-introduction.pdf"
                  target="_blank"
                  rel="noreferrer"
                >
                  <Download size={17} strokeWidth={1.5} />
                  查看产品介绍
                </a>
              </div>
            </div>
          </div>
        </section>
        <div className="shell promises">
          {capabilities.map(({ icon: Icon, title, short }) => (
            <div className="promise" key={title}>
              <span className="promise-icon">
                <Icon strokeWidth={1.5} size={23} />
              </span>
              <div>
                <strong>{title}</strong>
                <span>{short.replace("，", "，\n")}</span>
              </div>
            </div>
          ))}
        </div>

        <section id="listen" className="listening section-space">
          <div className="shell">
            <div className="section-heading">
              <p className="eyebrow">先听一段，再了解更多</p>
              <h2>真实场景，听见沟通的不同</h2>
              <p>从一次续保提醒，到一次老客户召回。选一个你的业务场景，听听米米如何沟通。</p>
            </div>
            <RecordingStudio />
            <p className="recording-note">
              以上为产品场景录音，内容由米米科技提供。实际对话表现与场景配置及使用环境有关。
            </p>
          </div>
        </section>

        <section id="product" className="product-section section-space">
          <div className="shell">
            <div className="section-heading">
              <p className="eyebrow">不止拨出电话</p>
              <h2>
                从一声“您好”，<span>到一条有价值的线索</span>
              </h2>
              <p>让客户触达、自然沟通与线索整理，连接成一套工作方式。</p>
            </div>
            <div className="feature-tabs" role="tablist" aria-label="产品优势">
              {capabilities.map(({ title, icon: Icon }, i) => (
                <button
                  key={title}
                  role="tab"
                  aria-selected={active === i}
                  aria-controls="feature-panel"
                  id={`feature-tab-${i}`}
                  className={active === i ? "feature-tab active" : "feature-tab"}
                  onClick={() => setActive(i)}
                >
                  <Icon strokeWidth={1.5} size={21} />
                  {title}
                </button>
              ))}
            </div>
            <div
              id="feature-panel"
              role="tabpanel"
              aria-labelledby={`feature-tab-${active}`}
              className="feature-panel"
              key={active}
            >
              <div className="feature-text">
                <span className="feature-small">{feature.label}</span>
                <h3>{feature.short}</h3>
                <p>{feature.description}</p>
                <ul>
                  {feature.points.map((p) => (
                    <li key={p}>
                      <Check size={18} strokeWidth={1.5} />
                      {p}
                    </li>
                  ))}
                </ul>
              </div>
              <div className="feature-visual">
                <div className="feature-symbol">
                  <FeatureIcon size={52} strokeWidth={1.5} />
                </div>
                <div className="visual-connector" />
                <div className="feature-result">
                  <span>让每次沟通更有重点</span>
                  <p>{feature.result}</p>
                </div>
              </div>
            </div>
          </div>
        </section>

        <section id="workflow" className="workflow section-space">
          <div className="shell">
            <div className="section-heading">
              <p className="eyebrow">一套协同的外呼方式</p>
              <h2>盒子在店里，客户经营在线上</h2>
              <p>本地话机、云端 AI 与管理平台协同，门店集中掌握客户触达和后续跟进。</p>
            </div>
            <div className="architecture">
              <div>
                <Smartphone strokeWidth={1.5} />
                <strong>本地 AI 话机</strong>
                <span>自有号码 · 插卡联网</span>
              </div>
              <span className="connection-line" />
              <div>
                <Cloud strokeWidth={1.5} />
                <strong>云端 AI 引擎</strong>
                <span>汽服知识 · 自然对话</span>
              </div>
              <span className="connection-line" />
              <div>
                <Monitor strokeWidth={1.5} />
                <strong>Web 管理平台</strong>
                <span>外呼计划 · 质检与线索</span>
              </div>
            </div>
            <div className="workflow-steps">
              {[
                { icon: Users, title: "导入客户名单", desc: "围绕已有客户关系开展触达" },
                { icon: SlidersHorizontal, title: "配置外呼计划", desc: "匹配业务场景与沟通目标" },
                { icon: PhoneCall, title: "AI 自动沟通", desc: "完成触达，识别客户需求" },
                { icon: ListChecks, title: "人工跟进线索", desc: "依据摘要与意向安排后续服务" },
              ].map(({ icon: Icon, title, desc }) => (
                <div className="workflow-step" key={title}>
                  <Icon strokeWidth={1.5} size={21} />
                  <h3>{title}</h3>
                  <p>{desc}</p>
                </div>
              ))}
            </div>
          </div>
        </section>

        <section id="faq" className="faq-section section-space">
          <div className="shell faq-layout">
            <div className="section-heading">
              <p className="eyebrow">你可能还想了解</p>
              <h2>关于米米智能外呼</h2>
              <p>从设备到使用，把产品了解得更清楚。</p>
              <a className="text-link" href="/product-introduction.pdf" target="_blank" rel="noreferrer">
                <Download size={17} strokeWidth={1.5} />
                阅读完整产品介绍
              </a>
            </div>
            <div className="faq-list">
              {faqs.map(([q, a]) => (
                <details key={q}>
                  <summary>
                    {q}
                    <ChevronDown size={18} strokeWidth={1.5} />
                  </summary>
                  <p>{a}</p>
                </details>
              ))}
            </div>
          </div>
        </section>
        <section className="closing">
          <div className="shell">
            <AudioLines size={34} strokeWidth={1.5} />
            <h2>好沟通，让每一次触达更有价值</h2>
            <p>AI 负责触达与整理，门店聚焦跟进与服务。</p>
            <a className="button primary" href="#listen">
              <Headphones size={18} strokeWidth={1.5} />
              体验场景录音
            </a>
          </div>
        </section>
      </main>
      <footer>
        <div className="shell footer-inner">
          <a className="brand" href="#">
            <AudioLines strokeWidth={1.5} />
            <span>米米智能外呼</span>
          </a>
          <p>阿基米米科技（北京）有限公司</p>
          <span>为汽车服务门店而生</span>
        </div>
      </footer>
    </>
  );
}
