import React from "react";
import Markdown from "react-markdown";
import remarkGfm from "remark-gfm";

/** No raw HTML, remote images, active URLs or embedded content.
 * Navigation is separately resolved by the server's exact graph links.
 * Unresolved Markdown locators remain visible, not silently redirected.
 */
export function SafeMarkdown({source}: {source:string}) {
  return <div className="markdown"><Markdown skipHtml remarkPlugins={[remarkGfm]}
    components={{
      a:({children,href})=><span className="unresolved-link" title={href}>{children}</span>,
      img:({alt})=><span className="muted">[Image: {alt||"not rendered"}]</span>,
      input:({checked})=><input type="checkbox" checked={!!checked} disabled readOnly/>
    }}>{source}</Markdown></div>;
}
