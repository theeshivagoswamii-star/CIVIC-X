import { describe, expect, it } from "vitest";
import React from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { PriorityBadge, StatusBadge } from "@/components/StatusBadge";

describe("StatusBadge and PriorityBadge", () => {
  it("renders formatted issue lifecycle status", () => {
    const html = renderToStaticMarkup(React.createElement(StatusBadge, { status: "AWAITING_CITIZEN_VERIFICATION" }));
    expect(html).toContain("AWAITING CITIZEN VERIFICATION");
  });

  it("renders priority badge", () => {
    const html = renderToStaticMarkup(React.createElement(PriorityBadge, { priority: "critical" }));
    expect(html).toContain("critical");
  });
});

