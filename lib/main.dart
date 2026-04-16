import 'dart:async';

import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'package:m3ak/services/user_history_manager.dart';
import 'package:m3ak/services/voice_command_service.dart';
import 'package:m3ak/screens/learning_center_screen.dart';
import 'package:m3ak/screens/sign_language_screen.dart';
import 'package:m3ak/screens/practical_scenarios_screen.dart';
import 'package:m3ak/screens/converter_screen.dart';
import 'package:m3ak/screens/daily_challenge_screen.dart'; // ✅ NOUVEAU IMPORT
import 'package:m3ak/screens/sign_chatbot_screen.dart';
import 'package:m3ak/screens/sign_phrase_ai_screen.dart';
import 'package:m3ak/screens/assistive_communication_screen.dart';
import 'package:m3ak/screens/face_recognition_screen.dart';
import 'package:m3ak/screens/external_ai_studio_screen.dart';
import 'package:m3ak/screens/accessibility_questionnaire_screen.dart';
import 'package:m3ak/models/accessibility_navigation_profile.dart';
import 'package:m3ak/services/accessibility_preferences_service.dart';
import 'package:m3ak/services/api_service.dart'; // ✅ Pour context.apiService
void main() {
  WidgetsFlutterBinding.ensureInitialized();
  FlutterError.onError = (details) {
    FlutterError.presentError(details);
    debugPrint('FlutterError: ${details.exceptionAsString()}');
  };
  PlatformDispatcher.instance.onError = (error, stack) {
    debugPrint('Uncaught: $error');
    return true;
  };
  runApp(const MyApp());
}

class MyApp extends StatelessWidget {
  const MyApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MultiProvider(
      providers: [
        Provider<UserHistoryManager>(
          create: (_) => UserHistoryManager(userId: 1),
        ),
      ],
      child: MaterialApp(
        title: 'M3AK - Inclusion Tunisie',
        debugShowCheckedModeBanner: false,
        theme: ThemeData(
          colorScheme: ColorScheme.fromSeed(
            seedColor: const Color(0xFF2196F3),
            primary: const Color(0xFF2196F3),
            secondary: const Color(0xFF03A9F4),
          ),
          useMaterial3: true,
        ),
        home: const HomeScreen(),
      ),
    );
  }
}

class HomeScreen extends StatefulWidget {
  const HomeScreen({super.key});

  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> {
  final VoiceCommandService _voiceService = VoiceCommandService();
  bool _voiceInitialized = false;
  AccessibilityNavigationProfile _navProfile =
      AccessibilityNavigationProfile.defaultProfile;

  @override
  void initState() {
    super.initState();
    _bootstrapHome();
  }

  Future<void> _bootstrapHome() async {
    final loaded = await AccessibilityPreferencesService().load();
    if (mounted) {
      setState(() => _navProfile = loaded);
    }

    try {
      // Laisse le 1er frame s’afficher (évite conflits micro / moteur vocal sur certains OPPO).
      await Future<void>.delayed(const Duration(milliseconds: 600));
      if (!mounted) return;
      print('🎤 Initialisation du service de commande vocale...');
      final initialized = await _voiceService.initialize();
      if (initialized && mounted) {
        print('✅ Service vocal initialisé avec succès');
        setState(() => _voiceInitialized = true);
        _startVoiceListening();
      } else {
        print('❌ Échec de l\'initialisation du service vocal');
      }
    } catch (e) {
      print('❌ Erreur lors de l\'initialisation vocale: $e');
    }

    if (!mounted) return;
    if (!_navProfile.questionnaireCompleted) {
      WidgetsBinding.instance.addPostFrameCallback((_) {
        if (mounted) _openQuestionnaire(isFirstRun: true);
      });
    }
  }

  Future<void> _openQuestionnaire({bool isFirstRun = false}) async {
    await _voiceService.stopListening();
    if (!mounted) return;
    await Navigator.push<bool>(
      context,
      MaterialPageRoute(
        builder: (_) => AccessibilityQuestionnaireScreen(
          isFirstRun: isFirstRun,
          initial: _navProfile,
        ),
      ),
    );
    if (!mounted) return;
    final again = await AccessibilityPreferencesService().load();
    setState(() => _navProfile = again);
    if (_voiceInitialized) _startVoiceListening();
  }

  String _voiceBannerHint() {
    final emphasize = _navProfile.emphasizeVoiceNavigation;
    if (emphasize && _voiceService.isListening) {
      return 'Navigation vocale — dites par exemple : « ouvrir chatbot », « reconnaissance faciale », '
          '« open chat », ou le nom d’un module.';
    }
    if (_voiceService.isListening) {
      return 'Écoute active - Dites "ouvrir chatbot" ou "open chat"';
    }
    return 'Écoute inactive - Cliquez pour redémarrer';
  }

  void _startVoiceListening() {
    _voiceService.startListening(_onHomeVoiceCommand);
    Future.delayed(const Duration(milliseconds: 500), () {
      if (mounted) setState(() {});
    });
  }

  /// Une seule session micro à la fois : on coupe l’écoute accueil pendant un sous-écran vocal.
  Future<void> _onHomeVoiceCommand(String command) async {
    print('📱 Commande reçue dans HomeScreen: $command');
    if (!mounted) return;

    if (command == 'open_chatbot') {
      print('🚀 Ouverture du chatbot...');
      await _voiceService.stopListening();
      if (!mounted) return;
      await Navigator.push(
        context,
        MaterialPageRoute(builder: (_) => const SignChatbotScreen()),
      );
      if (mounted) _startVoiceListening();
      return;
    }

    if (command == 'open_face_recognition') {
      print('🚀 Ouverture de M3AK Visage...');
      await _voiceService.stopListening();
      if (!mounted) return;
      await Navigator.push(
        context,
        MaterialPageRoute(builder: (_) => const FaceRecognitionScreen()),
      );
      if (mounted) _startVoiceListening();
    }
  }

  @override
  void dispose() {
    _voiceService.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final expandedTouch = _navProfile.useExpandedTouchTargets;
    return Scaffold(
      appBar: AppBar(
        title: const Text('M3AK'),
        backgroundColor: Colors.blue.shade700,
        foregroundColor: Colors.white,
        actions: [
          IconButton(
            icon: const Icon(Icons.accessibility_new),
            tooltip: 'Questionnaire navigation (selon votre handicap)',
            onPressed: () => _openQuestionnaire(isFirstRun: false),
          ),
        ],
      ),
      floatingActionButton: _navProfile.emphasizeVoiceNavigation
          ? FloatingActionButton.extended(
              backgroundColor: const Color(0xFF2563EB),
              foregroundColor: Colors.white,
              icon: const Icon(Icons.forum),
              label: const Text('Chat signes'),
              onPressed: () {
                Navigator.push(
                  context,
                  MaterialPageRoute(builder: (_) => const SignChatbotScreen()),
                );
              },
            )
          : FloatingActionButton(
              backgroundColor: const Color(0xFF2563EB),
              foregroundColor: Colors.white,
              tooltip: 'IA Chat Signes',
              onPressed: () {
                Navigator.push(
                  context,
                  MaterialPageRoute(builder: (_) => const SignChatbotScreen()),
                );
              },
              child: const Icon(Icons.forum),
            ),
      floatingActionButtonLocation: FloatingActionButtonLocation.endFloat,
      body: Container(
        decoration: BoxDecoration(
          gradient: LinearGradient(
            begin: Alignment.topCenter,
            end: Alignment.bottomCenter,
            colors: [Colors.blue.shade50, Colors.white],
          ),
        ),
        child: SafeArea(
          child: SingleChildScrollView(
            padding: const EdgeInsets.all(20),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                _buildActiveNavigationBanner(),
                // Indicateur d'écoute vocale (discret)
                if (_voiceInitialized)
                  Container(
                    width: double.infinity,
                    margin: const EdgeInsets.only(bottom: 12),
                    padding: EdgeInsets.symmetric(
                      horizontal: expandedTouch ? 16 : 12,
                      vertical: expandedTouch ? 12 : 6,
                    ),
                    decoration: BoxDecoration(
                      color: Colors.green.shade50,
                      borderRadius: BorderRadius.circular(20),
                      border: Border.all(color: Colors.green.shade200, width: 1),
                    ),
                    child: Row(
                      children: [
                        Icon(
                          _voiceService.isListening ? Icons.mic : Icons.mic_none,
                          size: expandedTouch ? 22 : 14,
                          color: _voiceService.isListening ? Colors.green.shade700 : Colors.grey.shade600,
                        ),
                        const SizedBox(width: 6),
                        Expanded(
                          child: Text(
                            _voiceBannerHint(),
                            style: TextStyle(
                              fontSize: expandedTouch ? 14 : 11,
                              color: _voiceService.isListening ? Colors.green.shade700 : Colors.grey.shade600,
                              fontWeight: FontWeight.w500,
                            ),
                          ),
                        ),
                        const SizedBox(width: 8),
                        GestureDetector(
                          onTap: () {
                            print('🔄 Redémarrage manuel de l\'écoute...');
                            _startVoiceListening();
                            if (mounted) setState(() {});
                          },
                          child: Icon(
                            Icons.refresh,
                            size: expandedTouch ? 22 : 14,
                            color: Colors.green.shade700,
                          ),
                        ),
                        const SizedBox(width: 4),
                        GestureDetector(
                          onTap: () {
                            print('🧪 TEST: Simulation de la commande "open_chatbot"');
                            if (mounted) {
                              Navigator.push(
                                context,
                                MaterialPageRoute(builder: (_) => const SignChatbotScreen()),
                              );
                            }
                          },
                          child: Icon(
                            Icons.bug_report,
                            size: expandedTouch ? 22 : 14,
                            color: Colors.orange.shade700,
                          ),
                        ),
                      ],
                    ),
                  ),
                Center(
                  child: Column(
                    children: [
                      Container(
                        width: 100,
                        height: 100,
                        decoration: BoxDecoration(
                          color: Colors.blue.shade100,
                          shape: BoxShape.circle,
                        ),
                        child: const Icon(
                          Icons.accessibility_new,
                          size: 60,
                          color: Color(0xFF2196F3),
                        ),
                      ),
                      const SizedBox(height: 16),
                      Text(
                        'M3AK',
                        style: Theme.of(context)
                            .textTheme
                            .displaySmall
                            ?.copyWith(
                          fontWeight: FontWeight.bold,
                          color: Colors.blue.shade900,
                        ),
                      ),
                      const SizedBox(height: 8),
                      Text(
                        'Inclusion & Communication Accessible',
                        textAlign: TextAlign.center,
                        style: TextStyle(
                          fontSize: 16,
                          color: Colors.grey.shade600,
                        ),
                      ),
                    ],
                  ),
                ),

                const SizedBox(height: 40),

                // Module 1: Apprentissage Braille
                _buildModuleCard(
                  context,
                  icon: Icons.menu_book,
                  title: 'Apprentissage Braille',
                  description:
                  'Apprenez le Braille à votre rythme avec des exercices adaptés par IA',
                  color: Colors.blue,
                  expandedTouchTargets: expandedTouch,
                  onTap: () {
                    Navigator.push(
                      context,
                      MaterialPageRoute(
                          builder: (_) => const LearningCenterScreen()),
                    );
                  },
                ),

                const SizedBox(height: 16),

                // Module 2: Langue des signes
                _buildModuleCard(
                  context,
                  icon: Icons.pan_tool,
                  title: 'Langue des signes',
                  description:
                  'Cours interactifs avec reconnaissance gestuelle en temps réel',
                  color: Colors.green,
                  expandedTouchTargets: expandedTouch,
                  onTap: () {
                    Navigator.push(
                      context,
                      MaterialPageRoute(
                          builder: (_) => const SignLanguageScreen()),
                    );
                  },
                ),

                const SizedBox(height: 16),

                // Module 3: Scénarios pratiques
                _buildModuleCard(
                  context,
                  icon: Icons.emergency,
                  title: 'Scénarios pratiques',
                  description:
                  'Simulations de situations réelles (hôpital, transport, urgence)',
                  color: Colors.orange,
                  expandedTouchTargets: expandedTouch,
                  onTap: () {
                    Navigator.push(
                      context,
                      MaterialPageRoute(
                          builder: (_) =>
                          const PracticalScenariosScreen()),
                    );
                  },
                ),

                const SizedBox(height: 16),

                // ✅ Module 4: Challenge quotidien (MAINTENANT FONCTIONNEL)
                _buildModuleCard(
                  context,
                  icon: Icons.emoji_events,
                  title: 'Challenge quotidien',
                  description:
                  'Questions adaptées par modèle IA · Niveau 1',
                  color: Colors.purple,
                  expandedTouchTargets: expandedTouch,
                  onTap: () {
                    Navigator.push(
                      context,
                      MaterialPageRoute(
                        builder: (_) => DailyChallengeScreen(
                          userId: '1',
                          initialLevel: 1,
                          apiService: context.apiService,
                        ),
                      ),
                    );
                  },
                ),

                const SizedBox(height: 16),

                // Module 5: Convertisseur Braille
                _buildModuleCard(
                  context,
                  icon: Icons.swap_horiz,
                  title: 'Convertisseur Braille',
                  description:
                  'Traduisez instantanément vos textes en Braille et vice-versa',
                  color: Colors.teal,
                  expandedTouchTargets: expandedTouch,
                  onTap: () {
                    Navigator.push(
                      context,
                      MaterialPageRoute(
                          builder: (_) => const ConverterScreen()),
                    );
                  },
                ),

                _buildModuleCard(
                  context,
                  icon: Icons.auto_awesome,
                  title: 'IA Traducteur Signes',
                  description: 'Traduit texte vers signes et signes vers texte',
                  color: const Color(0xFF2563EB),
                  expandedTouchTargets: expandedTouch,
                  onTap: () {
                    Navigator.push(
                      context,
                      MaterialPageRoute(builder: (_) => const SignPhraseAiScreen()),
                    );
                  },
                ),

                const SizedBox(height: 16),

                _buildModuleCard(
                  context,
                  icon: Icons.hub,
                  title: 'Studio IA — PC (regard + audio signes)',
                  description:
                      'Lecture du regard par les yeux (webcam, ia_accessibilite) et M3AK Sign : audio → signes',
                  color: const Color(0xFF0f766e),
                  expandedTouchTargets: expandedTouch,
                  onTap: () {
                    Navigator.push(
                      context,
                      MaterialPageRoute(builder: (_) => const ExternalAiStudioScreen()),
                    );
                  },
                ),

                const SizedBox(height: 16),

                _buildModuleCard(
                  context,
                  icon: Icons.record_voice_over,
                  title: 'Assistant Vocal & Urgence',
                  description: 'Parler rapidement avec gros boutons, voix et vibration',
                  color: const Color(0xFF111827),
                  expandedTouchTargets: expandedTouch,
                  onTap: () {
                    Navigator.push(
                      context,
                      MaterialPageRoute(builder: (_) => const AssistiveCommunicationScreen()),
                    );
                  },
                ),

                const SizedBox(height: 16),

                // Module M3AK Visage
                _buildModuleCard(
                  context,
                  icon: Icons.face,
                  title: 'M3AK Visage',
                  description: 'Reconnaissance faciale vocale pour personnes non-voyantes',
                  color: const Color(0xFF9C27B0),
                  expandedTouchTargets: expandedTouch,
                  onTap: () {
                    Navigator.push(
                      context,
                      MaterialPageRoute(builder: (_) => const FaceRecognitionScreen()),
                    );
                  },
                ),

                const SizedBox(height: 30),

                Center(
                  child: Text(
                    '🇹🇳 Pour une Tunisie inclusive 🇹🇳',
                    style: TextStyle(
                      color: Colors.grey.shade500,
                      fontStyle: FontStyle.italic,
                    ),
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }

  Widget _buildActiveNavigationBanner() {
    final mode = _navProfile.mode;
    late final String title;
    late final String subtitle;
    switch (mode) {
      case AccessibilityNavigationMode.tactile:
        return const SizedBox.shrink();
      case AccessibilityNavigationMode.voix:
        title = 'Profil : navigation surtout par la voix';
        subtitle =
            'Les commandes vocales sont mises en avant. Dites « ouvrir chatbot » ou « reconnaissance faciale ».';
        break;
      case AccessibilityNavigationMode.regardYeux:
        title = 'Profil : regard (yeux) + grosses cibles';
        subtitle =
            'Sur téléphone : cartes agrandies. Sur PC : votre modèle lit le regard (webcam) dans ia_accessibilite — Studio IA — PC.';
        break;
      case AccessibilityNavigationMode.voixEtTactile:
        title = 'Profil : voix + grosses cibles';
        subtitle =
            'Vous avez l’écoute et les aides vocales du mode « surtout voix », et les cartes / zones '
            'tactiles agrandies du mode « regard » (sans caméra). Parlez ou tapez, au choix.';
        break;
    }
    return Padding(
      padding: const EdgeInsets.only(bottom: 12),
      child: Material(
        color: const Color(0xFF0f766e).withValues(alpha: 0.12),
        borderRadius: BorderRadius.circular(14),
        child: Padding(
          padding: const EdgeInsets.all(14),
          child: Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Icon(Icons.info_outline, color: Color(0xFF0f766e)),
              const SizedBox(width: 10),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      title,
                      style: const TextStyle(
                        fontWeight: FontWeight.bold,
                        fontSize: 15,
                        color: Color(0xFF0f766e),
                      ),
                    ),
                    const SizedBox(height: 4),
                    Text(
                      subtitle,
                      style: TextStyle(fontSize: 13, height: 1.3, color: Colors.grey.shade800),
                    ),
                  ],
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildModuleCard(
    BuildContext context, {
    required IconData icon,
    required String title,
    required String description,
    required Color color,
    required VoidCallback onTap,
    bool expandedTouchTargets = false,
  }) {
    final iconSize = expandedTouchTargets ? 48.0 : 40.0;
    final titleStyle = Theme.of(context).textTheme.titleLarge?.copyWith(
          fontWeight: FontWeight.bold,
          color: color,
          fontSize: expandedTouchTargets ? 20 : null,
        );
    final descSize = expandedTouchTargets ? 15.0 : 14.0;
    final pad = expandedTouchTargets ? 24.0 : 20.0;
    final minH = expandedTouchTargets ? 88.0 : 0.0;

    return Semantics(
      button: true,
      label: '$title. $description',
      child: Card(
        elevation: 4,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(16),
        ),
        child: InkWell(
          onTap: onTap,
          borderRadius: BorderRadius.circular(16),
          child: ConstrainedBox(
            constraints: BoxConstraints(minHeight: minH),
            child: Padding(
              padding: EdgeInsets.all(pad),
              child: Row(
                children: [
                  Container(
                    padding: EdgeInsets.all(expandedTouchTargets ? 14 : 12),
                    decoration: BoxDecoration(
                      color: color.withValues(alpha: 0.1),
                      borderRadius: BorderRadius.circular(12),
                    ),
                    child: Icon(
                      icon,
                      size: iconSize,
                      color: color,
                    ),
                  ),
                  SizedBox(width: expandedTouchTargets ? 18 : 16),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(title, style: titleStyle),
                        SizedBox(height: expandedTouchTargets ? 6 : 4),
                        Text(
                          description,
                          style: TextStyle(
                            fontSize: descSize,
                            color: Colors.grey.shade600,
                            height: 1.25,
                          ),
                        ),
                      ],
                    ),
                  ),
                  Icon(
                    Icons.arrow_forward_ios,
                    color: color,
                    size: expandedTouchTargets ? 20 : 16,
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}