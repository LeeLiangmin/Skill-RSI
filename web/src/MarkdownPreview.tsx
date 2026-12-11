import DOMPurify from "dompurify";
import { marked } from "marked";
import { useMemo } from "react";

marked.setOptions({
  gfm: true,
  breaks: false,
});

export function MarkdownPreview({ content }: { content: string }) {
  const html = useMemo(() => {
    const raw = marked.parse(content || "", { async: false }) as string;
    return DOMPurify.sanitize(raw);
  }, [content]);

  return <div className="md-preview" dangerouslySetInnerHTML={{ __html: html }} />;
}
