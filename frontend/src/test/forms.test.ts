import { describe, expect, it } from "vitest";
import { validateCustomer, validateService } from "../validation/forms";

describe("form validation", () => {
  it("rejects incomplete customer data", () => {
    const errors = validateCustomer({
      first_name: "",
      last_name: "Nouri",
      email: "not-an-email",
      phone_number: "",
      registration_date: "",
    });
    expect(errors.first_name).toBeTruthy();
    expect(errors.email).toBeTruthy();
    expect(errors.phone_number).toBeTruthy();
    expect(errors.registration_date).toBeTruthy();
  });

  it("requires a customer and service type", () => {
    const errors = validateService({
      name: "sara-vps-01",
      customer_id: 0,
      service_type_id: 0,
      creation_date: "2026-02-01",
    });
    expect(errors.customer_id).toBeTruthy();
    expect(errors.service_type_id).toBeTruthy();
  });
});
