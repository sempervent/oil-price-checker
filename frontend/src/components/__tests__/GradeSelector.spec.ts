import { mount } from "@vue/test-utils";
import { describe, expect, it } from "vitest";
import GradeSelector from "../GradeSelector.vue";

describe("GradeSelector", () => {
  it("renders a select", () => {
    const w = mount(GradeSelector, {
      props: {
        modelValue: "REGULAR",
        "onUpdate:modelValue": () => {},
      },
    });
    expect(w.find("select").exists()).toBe(true);
  });
});
