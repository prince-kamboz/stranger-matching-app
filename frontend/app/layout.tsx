import "./globals.css";
import UserMenu from "./components/UserMenu";

export const metadata = {
  title: "Stranger Matching App",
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
        <nav className="nav">
          <div className="brand">Stranger Matching App</div>
          <div className="nav-links">
            <a href="/">Match</a>
            <a href="/profile">Profile</a>
            <a href="/friends">Friends</a>
            <a href="/connections">Connections</a>
          </div>
          <UserMenu />
        </nav>
        {children}
      </body>
    </html>
  );
}
