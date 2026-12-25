import type { Metadata } from "next";
import "./globals.css";
export const metadata: Metadata = {
  title: "米米智能外呼｜接起门店生意新机会",
  description: "专为汽车服务场景打造。本店号码外呼、真人感对话、线索自动整理。在线试听七段产品场景录音。",
  robots: { index: false, follow: false },
};
export default function Layout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="zh-CN">
      <body>{children}</body>
    </html>
  );
}
