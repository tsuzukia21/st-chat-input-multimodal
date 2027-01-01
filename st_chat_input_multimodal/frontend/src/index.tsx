import {
  FrontendRenderer,
  FrontendRendererArgs,
} from "@streamlit/component-v2-lib"
import { StrictMode } from "react"
import { createRoot, Root } from "react-dom/client"

import MyComponent, {
  MyComponentDataShape,
  MyComponentStateShape,
} from "./MyComponent"

const reactRoots: WeakMap<FrontendRendererArgs["parentElement"], Root> =
  new WeakMap()

const getReactRootElement = (
  parentElement: FrontendRendererArgs["parentElement"]
): HTMLElement => {
  const existingRoot = parentElement.querySelector(".react-root")
  if (existingRoot instanceof HTMLElement) {
    return existingRoot
  }

  const rootElement = document.createElement("div")
  rootElement.className = "react-root"
  parentElement.appendChild(rootElement)
  return rootElement
}

const MyComponentRoot: FrontendRenderer<
  MyComponentStateShape,
  MyComponentDataShape
> = args => {
  const { data, parentElement, setTriggerValue } = args
  const rootElement = getReactRootElement(parentElement)

  let reactRoot = reactRoots.get(parentElement)
  if (!reactRoot) {
    reactRoot = createRoot(rootElement)
    reactRoots.set(parentElement, reactRoot)
  }

  reactRoot.render(
    <StrictMode>
      <MyComponent data={data ?? {}} setTriggerValue={setTriggerValue} />
    </StrictMode>
  )

  return () => {
    const mountedRoot = reactRoots.get(parentElement)
    if (mountedRoot) {
      mountedRoot.unmount()
      reactRoots.delete(parentElement)
    }
  }
}

export default MyComponentRoot
