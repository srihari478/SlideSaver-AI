import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;
import 'dart:convert';
import 'dart:html' as html;

void main() {
  runApp(const SlideSaverApp());
}

class SlideSaverApp extends StatelessWidget {
  const SlideSaverApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      debugShowCheckedModeBanner: false,
      title: 'SlideSaver Pro',
      theme: ThemeData(
        primarySwatch: Colors.indigo, // Changed to Indigo for a Pro look
        scaffoldBackgroundColor: const Color(0xFFF5F5F7),
      ),
      home: const SlideSaverHome(),
    );
  }
}

class SlideSaverHome extends StatefulWidget {
  const SlideSaverHome({super.key});

  @override
  State<SlideSaverHome> createState() => _SlideSaverHomeState();
}

class _SlideSaverHomeState extends State<SlideSaverHome> {
  final TextEditingController _topicController = TextEditingController();
  bool _isLoading = false;
  
  // --- NEW CONTROLS ---
  double _slideCount = 3; // Default 3 slides
  String _selectedTheme = "Light"; // Default theme
  final List<String> _themes = ["Light", "Dark", "Blue", "Orange"];

  void _generatePresentation() async {
    if (_topicController.text.isEmpty) return;

    setState(() {
      _isLoading = true;
    });

    var url = Uri.parse('http://127.0.0.1:5000/generate_ppt');

    try {
      var response = await http.post(
        url,
        headers: {"Content-Type": "application/json"},
        body: jsonEncode({
          "topic": _topicController.text,
          "slide_count": _slideCount.toInt(), // Send the number
          "theme": _selectedTheme // Send the color choice
        }),
      );
      
      if (response.statusCode == 200) {
        var data = jsonDecode(response.body);
        var filename = data['file'];
        var downloadUrl = "http://127.0.0.1:5000/download/$filename";
        html.AnchorElement anchor = html.AnchorElement(href: downloadUrl);
        anchor.download = filename;
        anchor.click();
      } else {
        print("Server Error: ${response.statusCode}");
      }
    } catch (e) {
      print("Connection Failed: $e");
    } finally {
      setState(() {
        _isLoading = false;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text("SlideSaver Pro 🚀"), centerTitle: true),
      body: Center(
        child: Container(
          width: 450, // Made it slightly wider
          padding: const EdgeInsets.all(25),
          decoration: BoxDecoration(
            color: Colors.white,
            borderRadius: BorderRadius.circular(20),
            boxShadow: [
              BoxShadow(color: Colors.black12, blurRadius: 15, offset: const Offset(0, 5)),
            ],
          ),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Text("Create Presentation", style: TextStyle(fontSize: 24, fontWeight: FontWeight.bold)),
              const SizedBox(height: 20),
              
              // 1. Topic Input
              TextField(
                controller: _topicController,
                decoration: InputDecoration(
                  labelText: "Topic (e.g., Quantum Physics)",
                  border: OutlineInputBorder(borderRadius: BorderRadius.circular(10)),
                  prefixIcon: const Icon(Icons.search),
                ),
              ),
              const SizedBox(height: 20),

              // 2. Slide Count Slider
              Text("Number of Slides: ${_slideCount.toInt()}", style: const TextStyle(fontWeight: FontWeight.bold)),
              Slider(
                value: _slideCount,
                min: 1,
                max: 10,
                divisions: 9,
                label: "${_slideCount.toInt()}",
                onChanged: (value) {
                  setState(() {
                    _slideCount = value;
                  });
                },
              ),
              const SizedBox(height: 10),

              // 3. Theme Selector
              const Text("Visual Style", style: TextStyle(fontWeight: FontWeight.bold)),
              const SizedBox(height: 5),
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 10),
                decoration: BoxDecoration(
                  border: Border.all(color: Colors.grey),
                  borderRadius: BorderRadius.circular(10),
                ),
                child: DropdownButtonHideUnderline(
                  child: DropdownButton<String>(
                    value: _selectedTheme,
                    isExpanded: true,
                    items: _themes.map((String value) {
                      return DropdownMenuItem<String>(
                        value: value,
                        child: Text(value),
                      );
                    }).toList(),
                    onChanged: (newValue) {
                      setState(() {
                        _selectedTheme = newValue!;
                      });
                    },
                  ),
                ),
              ),
              const SizedBox(height: 30),

              // 4. Generate Button
              _isLoading
                  ? const Center(child: CircularProgressIndicator())
                  : SizedBox(
                      width: double.infinity,
                      height: 50,
                      child: ElevatedButton(
                        onPressed: _generatePresentation,
                        style: ElevatedButton.styleFrom(
                          backgroundColor: Colors.indigo,
                          foregroundColor: Colors.white,
                          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
                        ),
                        child: const Text("Generate Deck", style: TextStyle(fontSize: 16)),
                      ),
                    ),
            ],
          ),
        ),
      ),
    );
  }
}