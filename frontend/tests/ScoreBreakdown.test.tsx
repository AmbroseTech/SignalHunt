import React from "react";
import { render, screen } from "@testing-library/react";
import { describe, it, expect } from "vitest";
import { ScoreBreakdown } from "@/components/ScoreBreakdown";

describe("ScoreBreakdown", () => {
  it("renders insufficient data status honestly without fabricating a score", () => {
    render(
      <ScoreBreakdown
        score={{
          status: "insufficient_data",
          total_score: null,
          explanation: "Minimum 2 records required",
          insufficient_data_reason: "Only 1 supporting discussion observed.",
          dimensions: {},
          weights: {},
        }}
      />
    );
    expect(screen.getByText(/Insufficient Data/i)).toBeInTheDocument();
    expect(screen.getByText(/Only 1 supporting discussion observed/i)).toBeInTheDocument();
  });

  it("renders transparent weighted score breakdown when scored", () => {
    render(
      <ScoreBreakdown
        score={{
          status: "scored",
          total_score: 74.5,
          explanation: "Weighted score 74.5/100 computed from 4 evidence records.",
          insufficient_data_reason: null,
          weights: { frequency: 0.2 },
          dimensions: {
            frequency: {
              score: 75,
              weight: 0.2,
              contribution: 15,
              rationale: "4 unique supporting discussions observed",
            },
          },
        }}
      />
    );
    expect(screen.getByText("74.5")).toBeInTheDocument();
    expect(screen.getByText(/4 unique supporting discussions observed/i)).toBeInTheDocument();
  });
});
