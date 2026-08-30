"use client";

import type { ReactNode } from "react";
import { memo } from "react";

export type MessageResponseProps = {
  children?: ReactNode;
  className?: string;
};

function renderInline(text: string, keyPrefix: string): ReactNode[] {
  const parts: ReactNode[] = [];
  const pattern = /(\*\*[^*]+\*\*|`[^`]+`)/g;
  let lastIndex = 0;
  let match: RegExpExecArray | null;
  let partIndex = 0;

  while ((match = pattern.exec(text)) !== null) {
    if (match.index > lastIndex) {
      parts.push(text.slice(lastIndex, match.index));
    }
    const token = match[0];
    const key = `${keyPrefix}-inline-${partIndex++}`;
    if (token.startsWith("**")) {
      parts.push(<strong key={key}>{token.slice(2, -2)}</strong>);
    } else {
      parts.push(<code key={key}>{token.slice(1, -1)}</code>);
    }
    lastIndex = pattern.lastIndex;
  }

  if (lastIndex < text.length) {
    parts.push(text.slice(lastIndex));
  }

  return parts.length ? parts : [text];
}

function isOrderedItem(line: string) {
  return /^\d+\.\s/.test(line);
}

function parseBriefingMarkdown(content: string): ReactNode[] {
  const lines = content.split("\n");
  const blocks: ReactNode[] = [];
  let index = 0;

  while (index < lines.length) {
    const line = lines[index];

    if (!line.trim()) {
      index += 1;
      continue;
    }

    if (line.startsWith("## ")) {
      blocks.push(
        <h2 key={`h2-${index}`}>{renderInline(line.slice(3), `h2-${index}`)}</h2>,
      );
      index += 1;
      continue;
    }

    if (line.startsWith("### ")) {
      blocks.push(
        <h3 key={`h3-${index}`}>{renderInline(line.slice(4), `h3-${index}`)}</h3>,
      );
      index += 1;
      continue;
    }

    if (line.startsWith("- ")) {
      const items: ReactNode[] = [];
      while (index < lines.length && lines[index].startsWith("- ")) {
        items.push(
          <li key={`li-${index}`}>
            {renderInline(lines[index].slice(2), `li-${index}`)}
          </li>,
        );
        index += 1;
      }
      blocks.push(<ul key={`ul-${index}`}>{items}</ul>);
      continue;
    }

    if (isOrderedItem(line)) {
      const items: ReactNode[] = [];
      while (index < lines.length && isOrderedItem(lines[index])) {
        items.push(
          <li key={`li-${index}`}>
            {renderInline(
              lines[index].replace(/^\d+\.\s/, ""),
              `li-${index}`,
            )}
          </li>,
        );
        index += 1;
      }
      blocks.push(<ol key={`ol-${index}`}>{items}</ol>);
      continue;
    }

    const paragraph: string[] = [];
    while (
      index < lines.length &&
      lines[index].trim() &&
      !lines[index].startsWith("#") &&
      !lines[index].startsWith("- ") &&
      !isOrderedItem(lines[index])
    ) {
      paragraph.push(lines[index].trim());
      index += 1;
    }

    blocks.push(
      <p key={`p-${index}`}>{renderInline(paragraph.join(" "), `p-${index}`)}</p>,
    );
  }

  return blocks;
}

export const MessageResponse = memo(
  ({ className, children }: MessageResponseProps) => {
    if (typeof children !== "string") {
      return (
        <article className={className} aria-label="Evidence briefing">
          {children}
        </article>
      );
    }

    return (
      <article className={className} aria-label="Evidence briefing">
        {parseBriefingMarkdown(children)}
      </article>
    );
  },
  (previous, next) => previous.children === next.children,
);

MessageResponse.displayName = "MessageResponse";
