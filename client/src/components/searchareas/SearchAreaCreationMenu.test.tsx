import { renderWithProviders } from "../../testutils";
import SearchAreaCreationMenu from "./SearchAreaCreationMenu";
import { act, screen } from "@testing-library/react";
import { LatLng } from "leaflet";

let mockHandlers: Record<string, (event: any) => void> = {};
jest.mock("react-leaflet", () => ({
  useMapEvents: (handlers: Record<string, (event: any) => void>) => {
    mockHandlers = handlers;
    return null;
  },
}));

function rightClick(target: Element) {
  act(() => {
    mockHandlers.contextmenu({
      latlng: new LatLng(42, 42),
      containerPoint: { x: 10, y: 20 },
      originalEvent: { target },
    });
  });
}

describe("SearchAreaCreationMenu", () => {
  it("offers both boxes on a right-click on bare map", () => {
    renderWithProviders(<SearchAreaCreationMenu />);
    rightClick(document.createElement("div"));
    expect(screen.getByText(/New Recon box here/)).toBeInTheDocument();
    expect(screen.getByText(/New KICAS box here/)).toBeInTheDocument();
  });

  it("leaves a right-click on a base or site alone", () => {
    renderWithProviders(<SearchAreaCreationMenu />);
    const site = document.createElement("div");
    site.className = "leaflet-interactive";
    rightClick(site);
    expect(screen.queryByText(/New Recon box here/)).toBeNull();
  });
});
