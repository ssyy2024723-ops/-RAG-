import "./globals.css";

export const metadata = {
  title: "Enterprise Knowledge Graph",
  description: "React workspace for document retrieval, chat, and knowledge graph operations."
};

export default function RootLayout({ children }) {
  return (
    <html lang="zh-CN">
      <body>{children}</body>
    </html>
  );
}
