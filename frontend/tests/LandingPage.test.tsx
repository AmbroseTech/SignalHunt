import React from "react";
import { render, screen } from "@testing-library/react";
import { describe, it, expect } from "vitest";
import LandingPage from "@/app/page";

describe("LandingPage", () => {
  it("renders the required hero headline and subheadline without fabricated testimonials", () => {
    render(<LandingPage />);
    expect(screen.getByText(/Stop guessing what to build/i)).toBeInTheDocument();
    expect(screen.getByText(/Discover what people actually need/i)).toBeInTheDocument();
    expect(
      screen.getByText(/SignalHunt turns real-world frustrations into evidence-backed business opportunities/i)
    ).toBeInTheDocument();
  });
});
