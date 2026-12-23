import {describe,it,expect} from "vitest";
import {statusClass,pretty} from "./api";
describe("UI data helpers",()=>{it("renders status categories",()=>{expect(statusClass("completed")).toBe("success");expect(statusClass("awaiting_approval")).toBe("warning");expect(statusClass("failed")).toBe("failure")});it("renders structured output",()=>expect(pretty({x:1})).toContain('"x": 1'))});
