const fs = require("node:fs")
const path = require("node:path")
const { JSDOM } = require("jsdom")

const assistantSource = fs.readFileSync(
  path.join(__dirname, "../../browser-extension/popup.js"),
  "utf8",
)

test("fills recognized blank fields and skips sensitive or already-filled inputs", () => {
  const dom = new JSDOM(`
    <label for="full-name">Full name</label><input id="full-name" />
    <label for="email">Email address</label><input id="email" type="email" />
    <label for="letter">Cover letter</label><textarea id="letter"></textarea>
    <label for="ssn">Social Security Number</label><input id="ssn" />
    <label for="phone">Phone number</label><input id="phone" value="Existing value" />
  `, { runScripts: "outside-only" })

  const getElementById = dom.window.document.getElementById.bind(dom.window.document)
  const popupControls = {
    packet: { addEventListener() {}, value: "" },
    paste: { addEventListener() {} },
    fill: { addEventListener() {} },
    status: { textContent: "" },
  }
  dom.window.document.getElementById = (id) => popupControls[id] || getElementById(id)
  dom.window.eval(assistantSource)
  const result = dom.window.fillRecognizedBlankFields({
    full_name: "Riley Example",
    email: "riley@example.com",
    profile: { full_name: "Riley Example", phone: "+1 555 0100" },
    cover_letter: "Hello hiring team.",
    form_answers: {},
  })
  expect(result.filled).toBe(3)
  expect(result.skipped).toBe(2)
  expect(dom.window.document.getElementById("full-name").value).toBe("Riley Example")
  expect(dom.window.document.getElementById("email").value).toBe("riley@example.com")
  expect(dom.window.document.getElementById("letter").value).toBe("Hello hiring team.")
  expect(dom.window.document.getElementById("ssn").value).toBe("")
  expect(dom.window.document.getElementById("phone").value).toBe("Existing value")
  dom.window.close()
})
