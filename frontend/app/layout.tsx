import "./globals.css";

export const metadata = {
  title: "Stranger Pairing",
  description: "Omegle-style pairing demo with LiveKit",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body>
        <div className="bg" />
        {children}
      </body>
    </html>
  );
}
