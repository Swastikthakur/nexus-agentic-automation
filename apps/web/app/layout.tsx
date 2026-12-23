import "./globals.css";
import type { Metadata } from "next";
export const metadata:Metadata={title:"NEXUS • Agentic Operations",description:"Governed agentic enterprise workflows"};
export default function RootLayout({children}:{children:React.ReactNode}){return <html lang="en"><body>{children}</body></html>}
