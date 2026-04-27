import "./globals.css";
import { AppProvider } from "../context/AppContext";

export const metadata = {
  title: "企业级知识图谱工作台",
  description: "用于文档检索、问答交互与知识图谱操作的中文工作台。"
};

export default function RootLayout({ children }) {
  return (
    <html lang="zh-CN">
      <body><AppProvider>{children}</AppProvider></body>
    </html>
  );
}
