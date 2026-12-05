export const metadata = { title: "NeuroFlow Dashboard" };

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body style={{ fontFamily: "system-ui", margin: 0, padding: "2rem", maxWidth: 800 }}>{children}</body>
    </html>
  );
}
