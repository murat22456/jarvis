import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:flutter_tts/flutter_tts.dart';
import 'package:http/http.dart' as http;
import 'package:shared_preferences/shared_preferences.dart';
import 'package:speech_to_text/speech_to_text.dart' as stt;
import 'package:uuid/uuid.dart';

const apiBase = String.fromEnvironment('JARVIS_API', defaultValue: 'http://192.168.1.194:8000');
void main() => runApp(const JarvisApp());

class JarvisApp extends StatelessWidget {
  const JarvisApp({super.key});
  @override
  Widget build(BuildContext context) => MaterialApp(
    title: 'JARVIS',
    debugShowCheckedModeBanner: false,
    theme: ThemeData.dark().copyWith(
      scaffoldBackgroundColor: const Color(0xFF071426),
      colorScheme: ColorScheme.fromSeed(seedColor: const Color(0xFF16C8F5), brightness: Brightness.dark),
    ),
    home: const HomePage(),
  );
}

class HomePage extends StatefulWidget {
  const HomePage({super.key});
  @override
  State<HomePage> createState() => _HomePageState();
}

class _HomePageState extends State<HomePage> {
  final name = TextEditingController();
  final input = TextEditingController();
  final tts = FlutterTts();
  final speech = stt.SpeechToText();
  final messages = <Map<String, String>>[];
  String? token;
  String? displayName;
  bool busy = false;
  bool listening = false;
  String status = 'Hazır';

  @override
  void initState() {
    super.initState();
    _load();
    tts.setLanguage('tr-TR');
    tts.setSpeechRate(0.48);
  }

  Future<void> _load() async {
    final prefs = await SharedPreferences.getInstance();
    final savedToken = prefs.getString('token');
    final savedName = prefs.getString('name');
    if (savedToken != null && savedName != null) {
      setState(() { token = savedToken; displayName = savedName; });
      await _history();
    }
  }

  Future<void> _register() async {
    if (name.text.trim().isEmpty) return;
    setState(() { busy = true; status = 'Bağlanıyor'; });
    try {
      final prefs = await SharedPreferences.getInstance();
      final installId = prefs.getString('install_id') ?? const Uuid().v4();
      await prefs.setString('install_id', installId);
      final res = await http.post(Uri.parse('$apiBase/v1/register'),
        headers: {'Content-Type': 'application/json'},
        body: jsonEncode({'install_id': installId, 'display_name': name.text.trim()}));
      if (res.statusCode != 200) throw Exception(res.body);
      final data = jsonDecode(res.body);
      await prefs.setString('token', data['access_token']);
      await prefs.setString('name', data['display_name']);
      setState(() { token = data['access_token']; displayName = data['display_name']; status = 'Çevrimiçi'; });
    } catch (e) {
      setState(() => status = 'Sunucu bağlantısı kurulamadı');
      _show('Bağlantı hatası: $e');
    } finally { setState(() => busy = false); }
  }

  Map<String, String> get auth => {'Authorization': 'Bearer $token', 'Content-Type': 'application/json'};

  Future<void> _history() async {
    if (token == null) return;
    try {
      final res = await http.get(Uri.parse('$apiBase/v1/history'), headers: auth);
      if (res.statusCode == 200) {
        final list = (jsonDecode(res.body) as List).cast<Map<String, dynamic>>();
        setState(() {
          messages
            ..clear()
            ..addAll(list.map((m) => {'role': m['role'].toString(), 'content': m['content'].toString()}));
        });
      }
    } catch (_) {}
  }

  Future<void> _send() async {
    final text = input.text.trim();
    if (text.isEmpty || token == null || busy) return;
    input.clear();
    setState(() { messages.add({'role': displayName ?? 'Sen', 'content': text}); busy = true; status = 'JARVIS düşünüyor'; });
    try {
      final res = await http.post(Uri.parse('$apiBase/v1/chat'), headers: auth, body: jsonEncode({'message': text}));
      if (res.statusCode != 200) throw Exception(res.body);
      final answer = jsonDecode(res.body)['answer'].toString();
      setState(() => messages.add({'role': 'JARVIS', 'content': answer}));
      await tts.speak(answer);
      setState(() => status = 'Çevrimiçi');
    } catch (e) {
      setState(() { messages.add({'role': 'HATA', 'content': e.toString()}); status = 'Bağlantı hatası'; });
    } finally { setState(() => busy = false); }
  }

  Future<void> _listen() async {
    if (listening) { await speech.stop(); setState(() => listening = false); return; }
    final available = await speech.initialize(onStatus: (s) => setState(() => listening = s == 'listening'));
    if (!available) { _show('Bu cihazda konuşma tanıma kullanılamıyor. Mikrofon iznini kontrol et.'); return; }
    await speech.listen(localeId: 'tr_TR', onResult: (r) {
      setState(() => input.text = r.recognizedWords);
      if (r.finalResult) setState(() => listening = false);
    });
  }

  void _show(String text) => showDialog(context: context, builder: (_) => AlertDialog(
    title: const Text('JARVIS'), content: Text(text),
    actions: [TextButton(onPressed: () => Navigator.pop(context), child: const Text('Tamam'))],
  ));

  @override
  Widget build(BuildContext context) {
    if (token == null) return Scaffold(
      body: Center(child: ConstrainedBox(constraints: const BoxConstraints(maxWidth: 420), child: Padding(
        padding: const EdgeInsets.all(28), child: Column(mainAxisSize: MainAxisSize.min, children: [
          const Icon(Icons.bubble_chart, size: 76, color: Color(0xFF16C8F5)),
          const Text('J.A.R.V.I.S', style: TextStyle(fontSize: 30, fontWeight: FontWeight.bold, color: Color(0xFF16C8F5))),
          const SizedBox(height: 12),
          const Text('Başlamak için adını yaz.', style: TextStyle(fontSize: 17)),
          const SizedBox(height: 18),
          TextField(controller: name, maxLength: 40, decoration: const InputDecoration(labelText: 'Adın', border: OutlineInputBorder())),
          const SizedBox(height: 12),
          FilledButton(onPressed: busy ? null : _register, child: Text(busy ? 'Bağlanıyor...' : 'Başla')),
          const SizedBox(height: 10),
          Text(status, style: const TextStyle(color: Colors.white60)),
        ]),
      ))),
    );
    return Scaffold(
      appBar: AppBar(title: Text('J.A.R.V.I.S • $displayName'), actions: [
        IconButton(tooltip: 'Konuşma geçmişini temizle', icon: const Icon(Icons.delete_outline), onPressed: () async {
          await http.delete(Uri.parse('$apiBase/v1/history'), headers: auth);
          setState(() => messages.clear());
        }),
      ]),
      body: Column(children: [
        Padding(padding: const EdgeInsets.all(10), child: Row(children: [
          const Icon(Icons.circle, color: Colors.green, size: 10), const SizedBox(width: 8), Text(status),
        ])),
        Expanded(child: ListView.builder(padding: const EdgeInsets.all(12), itemCount: messages.length, itemBuilder: (_, i) {
          final m = messages[i]; final mine = m['role'] != 'JARVIS' && m['role'] != 'HATA';
          return Align(alignment: mine ? Alignment.centerRight : Alignment.centerLeft, child: Container(
            constraints: const BoxConstraints(maxWidth: 340), margin: const EdgeInsets.symmetric(vertical: 5),
            padding: const EdgeInsets.all(13), decoration: BoxDecoration(
              color: mine ? const Color(0xFF124B70) : const Color(0xFF17263B), borderRadius: BorderRadius.circular(14)),
            child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Text(m['role']!, style: const TextStyle(color: Color(0xFF16C8F5), fontWeight: FontWeight.bold)),
              const SizedBox(height: 5), Text(m['content']!),
              if (!mine && m['role'] == 'JARVIS') Align(alignment: Alignment.centerRight,
                child: IconButton(icon: const Icon(Icons.volume_up), onPressed: () => tts.speak(m['content']!))),
            ]),
          ));
        })),
        SafeArea(child: Padding(padding: const EdgeInsets.all(10), child: Row(children: [
          IconButton(onPressed: _listen, icon: Icon(listening ? Icons.mic : Icons.mic_none, color: listening ? Colors.redAccent : Colors.cyanAccent)),
          Expanded(child: TextField(controller: input, minLines: 1, maxLines: 4, decoration: const InputDecoration(hintText: 'JARVIS’e mesaj yaz...', border: OutlineInputBorder()))),
          const SizedBox(width: 8),
          IconButton(onPressed: busy ? null : _send, icon: const Icon(Icons.send, color: Colors.cyanAccent)),
        ]))),
      ]),
    );
  }
}
