# Smart Parking

A comprehensive Flutter application for reserving and managing parking spaces in real-time. Smart Parking enables users to search for available parking slots, make reservations, and check in using QR codes, while administrators can manage parking facilities and reservations.

## Features

### For Users
- **Authentication**: Secure login and registration with email/password
- **Parking Reservations**: Browse available parking slots and reserve them with flexible date/time options
- **Interactive Map**: Visual overview of all parking locations and slot availability
- **QR Code Check-in**: Quick check-in and check-out using QR code scanning
- **Active Reservations**: Real-time tracking of current and upcoming reservations
- **Reservation History**: Complete history of past reservations
- **User Profile**: Manage personal information and preferences
- **Push Notifications**: Receive timely alerts for reservation confirmations and reminders
- **Dark Mode Support**: Complete dark theme support for comfortable usage

### For Administrators
- **Dashboard**: Overview of parking facility status and key metrics
- **Parking Slot Management**: Create, edit, and manage parking spaces
- **Reservation Management**: View and manage user reservations
- **Availability Tracking**: Monitor real-time occupancy and available slots
- **Performance Monitoring**: Track app performance metrics with Firebase Performance

## Technology Stack

- **Framework**: Flutter 3.6.0+
- **Language**: Dart
- **Backend**: Firebase (Authentication, Realtime Database, Performance Monitoring)
- **State Management**: Provider
- **Notifications**: Awesome Notifications
- **QR Scanning**: Mobile Scanner
- **Validation**: Regexed Validator
- **UI Components**: Material Design, Font Awesome Icons
- **Localization**: Intl (Internationalization)

## Getting Started

### Prerequisites

- Flutter SDK 3.6.0 or higher (`flutter --version` to check)
- Dart SDK (comes with Flutter)
- Android Studio or Xcode for mobile development
- Firebase CLI (optional, for manual Firebase setup)
- A Firebase project configured for your platform(s)

### Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/yourusername/smartparking.git
   cd smartparking
   ```

2. **Get Flutter dependencies**
   ```bash
   flutter pub get
   ```

3. **Configure Firebase**
   - Ensure your Firebase configuration files are in place:
     - Android: `android/app/google-services.json`
     - iOS: Configure via Firebase Console
   - The app includes Firebase options in `lib/firebase_options.dart`

4. **Run the app**
   
   **For Android:**
   ```bash
   flutter run -d android
   ```
   
   **For iOS:**
   ```bash
   flutter run -d ios
   ```
   
   **For Web:**
   ```bash
   flutter run -d web
   ```

5. **Build for production**
   
   **Android APK:**
   ```bash
   flutter build apk --release
   ```
   
   **iOS App:**
   ```bash
   flutter build ios --release
   ```

### Project Structure

```
lib/
├── main.dart                    # App entry point and routing
├── firebase_options.dart        # Firebase configuration
├── models/
│   └── slot_layout_config.dart  # Parking slot data model
├── screens/                     # UI screens
│   ├── login_page.dart
│   ├── register_page.dart
│   ├── dashboard_page.dart      # Main user dashboard
│   ├── map_page.dart            # Parking location map
│   ├── reservation_page.dart    # Make new reservations
│   ├── active_reservations_page.dart
│   ├── history_page.dart
│   ├── profile_page.dart
│   ├── admin_dashboard_page.dart
│   ├── admin_parking_slots_page.dart
│   ├── admin_reservations_page.dart
│   └── qr/
│       └── qr_scanner_page.dart # QR code scanning
├── utils/
│   ├── app_state.dart           # App-wide state management
│   ├── admin_service.dart       # Admin operations
│   ├── notifications_manager.dart
│   └── themes.dart              # App theming (light/dark)
└── widgets/
    ├── navigation_bar.dart      # Bottom navigation
    └── password_field.dart      # Reusable password input
```

## Usage Examples

### User Login
The app starts with a login screen where users can authenticate using their email and password. First-time users can register by navigating to the registration page.

### Reserving a Parking Spot
1. Navigate to the Map page to view all available parking locations
2. Select a parking slot
3. On the Reservation page, choose your check-in date and time
4. Select a check-out time (maximum 7 days ahead)
5. Confirm your reservation

### Checking In with QR Code
1. Go to the QR Scanner page from the dashboard
2. Scan the QR code at your reserved parking spot
3. Confirm check-in when the scan is successful

### Admin Management
Administrators have access to:
- Dashboard with parking facility overview
- Parking slots page to manage available spaces
- Reservations page to view and manage all user reservations

## Configuration

### Theme Customization
Modify the theme configuration in [lib/utils/themes.dart](lib/utils/themes.dart) to customize colors and typography.

### Notification Settings
Adjust notification preferences in [lib/utils/notifications_manager.dart](lib/utils/notifications_manager.dart).

### Firebase Setup
Update Firebase configuration in:
- Android: `android/app/google-services.json`
- iOS: Configure via Xcode
- Configuration is automatically loaded from [lib/firebase_options.dart](lib/firebase_options.dart)

## Testing

Run the test suite with:
```bash
flutter test
```

Widget tests are located in the `test/` directory.

## Troubleshooting

**Build Issues:**
- Run `flutter clean` to remove build artifacts
- Delete `pubspec.lock` and re-run `flutter pub get`
- Ensure you're using a compatible Dart/Flutter version

**Firebase Connection Issues:**
- Verify your Firebase configuration files are correctly placed
- Check that your Firebase project has required authentication methods enabled
- Ensure your device has network connectivity

**Permission Errors:**
- Android: Check `android/app/src/main/AndroidManifest.xml` for required permissions
- iOS: Check `Info.plist` for permission descriptions
- Grant necessary permissions (camera, location) when prompted

## Support

- **Documentation**: Visit [Flutter documentation](https://flutter.dev/docs)
- **Firebase Help**: Check [Firebase documentation](https://firebase.google.com/docs)
- **Issue Reporting**: Open an issue on the repository for bugs or feature requests
- **Discussions**: Use the Discussions section for questions and ideas

## Contributing

We welcome contributions! Please follow these steps:

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/your-feature-name`
3. Make your changes and commit: `git commit -m 'Add your feature'`
4. Push to the branch: `git push origin feature/your-feature-name`
5. Open a Pull Request with a clear description of your changes

For detailed contribution guidelines, please refer to the main project repository.

## License

This project is private and not publicly licensed. For licensing questions, please contact the project maintainers.

## Maintainers

Matt - Project Lead and Developer

---

**Last Updated**: February 2026  
**Current Version**: 1.0.0  
**Platform Support**: Android, iOS, Web, Windows, macOS, Linux 
