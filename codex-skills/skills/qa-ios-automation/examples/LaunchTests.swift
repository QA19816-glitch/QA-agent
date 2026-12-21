import XCTest

final class LaunchTests: XCTestCase {
    func testLaunchAndReturn() {
        let app = XCUIApplication()
        app.launchArguments += ["-AppleLanguages", "(zh-Hans)"]
        app.launch()
        XCTAssertTrue(app.buttons["orderList"].waitForExistence(timeout: 10))
        app.buttons["orderList"].tap()
        XCTAssertTrue(app.navigationBars["订单"].waitForExistence(timeout: 5))
        XCUIDevice.shared.press(.home)
        app.activate()
        XCTAssertTrue(app.navigationBars["订单"].waitForExistence(timeout: 5))
    }
}
