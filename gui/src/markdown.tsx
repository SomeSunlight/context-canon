import React from "react";
import Markdown from "react-markdown";
import remarkGfm from "remark-gfm";

/** No raw HTML, remote images, browser URL navigation or embedded content.
 * Relative document links are requests to the scoped exact-package resolver.
 * All other locators remain inert. A rendered URL never becomes an href.
 */
export function SafeMarkdown({source, onNavigate, busy=false}: {
  source:string; onNavigate?:(href:string)=>void; busy?:boolean;
}) {
  return <div className="markdown"><Markdown skipHtml remarkPlugins={[remarkGfm]}
    components={{
      a:({children,href})=>{
        const relative=!!href&&!/^(?:[a-z][a-z0-9+.-]*:|[/\\#])/i.test(href);
        return onNavigate&&relative?<button type="button" className="markdown-link" title={"Open within exact observed package: "+href}
          disabled={busy} onClick={()=>onNavigate(href!)}>{children}</button>:
          <span className="unresolved-link" title={href?"Link not navigable here: "+href:"Unsupported link"}>{children}</span>;
      },
      img:({alt})=><span className="muted">[Image: {alt||"not rendered"}]</span>,
      input:({checked})=><input type="checkbox" checked={!!checked} disabled readOnly/>
    }}>{source}</Markdown></div>;
}
