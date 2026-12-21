import React from "react";
import { fireEvent, render, screen } from "@testing-library/react";
import { describe, it, expect, vi } from "vitest";
import LoginPage from "@/app/login/page";

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: vi.fn() }),
}));

vi.mock("@/lib/auth", () => ({
  useAuth: () => ({ login: vi.fn(), user: null, loading: false }),
}));

describe("LoginPage", () => {
  it("renders Continue with Google button and validates email input before submitting", () => {
    render(<LoginPage />);
    expect(screen.getByRole("button", { name: /Continue with Google/i })).toBeInTheDocument();
    const emailInput = screen.getByLabelText(/Email/i);
    fireEvent.change(emailInput, { target: { value: "not-an-email" } });
    fireEvent.submit(emailInput.closest("form")!);
    expect(screen.getByRole("alert")).toHaveTextContent(/valid email/i);
  });
});
